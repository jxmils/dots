import CryptoKit
import Foundation

/// Offline art lives once in the host or its embedded widget. Both targets use the same lookup.
enum MotionArtwork {
    private static let fileManager = FileManager.default
    private static let offlineRoots: [URL] = {
        var bundles = [Bundle.main]
        if let url = Bundle.main.builtInPlugInsURL?.appendingPathComponent("DotsWidget.appex"),
           let widget = Bundle(url: url) { bundles.append(widget) }
        return bundles.compactMap { $0.resourceURL?.appendingPathComponent("DotlingArt") }
    }()

    struct Catalog: Decodable {
        let revision: String
        let files: [String: String]
    }
    static let catalog: Catalog? = {
        guard let url = offlineRoots.first?.appendingPathComponent("catalog.json"),
              let data = try? Data(contentsOf: url) else { return nil }
        return try? JSONDecoder().decode(Catalog.self, from: data)
    }()
    static let cacheFolder = fileManager.urls(for: .cachesDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("DotlingMotions-v1", isDirectory: true)

    static func url(_ path: String) -> URL? {
        if let directory = CompanionArt.directory { return directory.appendingPathComponent(path) }
        for root in offlineRoots {
            let url = root.appendingPathComponent(path)
            if fileManager.fileExists(atPath: url.path) { return url }
        }
        guard let hash = catalog?.files[path] else { return nil }
        let url = cacheFolder.appendingPathComponent(hash)
        return fileManager.fileExists(atPath: url.path) ? url : nil
    }

    static func paths(_ action: DotlingAnimation, kind: CompanionKind, mood: Mood) -> [String] {
        if kind.hasMoodPoses {
            return Set(action.moodPoseIndices).sorted().filter { $0 != 0 }.map {
                "MoodPoses/\(kind.rawValue)-\(mood.rawValue)-\($0).webp"
            }
        }
        if [.studious, .sick, .workingOut].contains(mood) {
            let actions = action == .lookAround ? [action.rawValue, "lookDiagonal"] : [action.rawValue]
            return actions.map { "MoodMotion/\(kind.rawValue)-\(mood.rawValue)-\($0).webp" }
        }
        return [action.asset(for: kind) + ".png"]
    }
}

actor MotionDownloader {
    static let shared = MotionDownloader()
    private let session: URLSession = {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.urlCache = nil
        configuration.timeoutIntervalForRequest = 12
        configuration.timeoutIntervalForResource = 30
        return URLSession(configuration: configuration)
    }()
    private var pending: [String: Task<Void, Never>] = [:]
    private var retryAfter: [String: Date] = [:]
    private let maximumBytes = 64_000_000

    func prepare(_ paths: [String]) async {
        await withTaskGroup(of: Void.self) { group in
            for path in paths {
                group.addTask { await self.fetch(path) }
            }
        }
    }

    private func fetch(_ path: String) async {
        guard !Task.isCancelled, let catalog = MotionArtwork.catalog, let hash = catalog.files[path] else { return }
        let fm = FileManager.default
        let folder = MotionArtwork.cacheFolder
        let target = folder.appendingPathComponent(hash)
        if fm.fileExists(atPath: target.path) {
            try? fm.setAttributes([.modificationDate: Date()], ofItemAtPath: target.path)
            return
        }
        if let task = pending[hash] { await task.value; return }
        if let date = retryAfter[hash], date > Date() { return }
        let url = URL(string: "https://raw.githubusercontent.com/jxmils/dots/")!
            .appendingPathComponent(catalog.revision).appendingPathComponent("Resources").appendingPathComponent(path)
        let task = Task {
            do {
                let (temporary, response) = try await session.download(from: url)
                defer { try? fm.removeItem(at: temporary) }
                guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw URLError(.badServerResponse) }
                let bytes = try Data(contentsOf: temporary, options: .mappedIfSafe)
                let actual = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                guard actual == hash else { throw URLError(.cannotDecodeContentData) }
                try fm.createDirectory(at: folder, withIntermediateDirectories: true)
                try fm.moveItem(at: temporary, to: target)
                trim(folder)
                retryAfter.removeValue(forKey: hash)
            } catch {
                retryAfter[hash] = Date().addingTimeInterval(30)
            }
        }
        pending[hash] = task
        await task.value
        pending.removeValue(forKey: hash)
    }

    private func trim(_ folder: URL) {
        let fm = FileManager.default
        guard let urls = try? fm.contentsOfDirectory(at: folder, includingPropertiesForKeys: [.fileSizeKey, .contentModificationDateKey]) else { return }
        let entries = urls.compactMap { url -> (URL, Int, Date)? in
            guard let info = try? url.resourceValues(forKeys: [.fileSizeKey, .contentModificationDateKey]) else { return nil }
            return (url, info.fileSize ?? 0, info.contentModificationDate ?? .distantPast)
        }
        var bytes = entries.reduce(0) { $0 + $1.1 }
        for (url, size, _) in entries.sorted(by: { $0.2 < $1.2 }) {
            if bytes <= maximumBytes { break }
            if (try? fm.removeItem(at: url)) != nil { bytes -= size }
        }
    }
}
