import SwiftUI
import UIKit

enum DotsStyle {
    static let paper = Color(red: 0.98, green: 0.96, blue: 0.93)
    static let ink = Color(red: 0.20, green: 0.18, blue: 0.26)
    static let muted = Color(red: 0.44, green: 0.41, blue: 0.48)
    static let plum = Color(red: 0.43, green: 0.34, blue: 0.57)
    static let lilac = Color(red: 0.90, green: 0.85, blue: 0.96)
    static func round(_ size: CGFloat, weight: Font.Weight = .regular) -> Font {
        .system(size: size, weight: weight, design: .rounded)
    }
    static func brand(_ size: CGFloat) -> Font { .custom("Nunito-ExtraBold", size: size) }
}

extension Mood {
    var color: Color {
        switch self {
        case .happy: Color(red: 0.97, green: 0.79, blue: 0.25)
        case .calm: Color(red: 0.40, green: 0.69, blue: 0.49)
        case .sleepy: Color(red: 0.46, green: 0.43, blue: 0.72)
        case .sad: Color(red: 0.39, green: 0.61, blue: 0.81)
        case .overwhelmed: Color(red: 0.89, green: 0.46, blue: 0.42)
        case .focused: Color(red: 0.91, green: 0.65, blue: 0.24)
        case .sick: Color(red: 0.43, green: 0.66, blue: 0.61)
        case .studious: Color(red: 0.44, green: 0.53, blue: 0.79)
        case .workingOut: Color(red: 0.92, green: 0.52, blue: 0.30)
        }
    }
}

enum CompanionArt {
    static var directory: URL?
    private static let cache: NSCache<NSString, UIImage> = {
        let cache = NSCache<NSString, UIImage>()
        cache.totalCostLimit = 24 * 1024 * 1024
        cache.countLimit = 24
        return cache
    }()
    // New action strips can have their own layout; existing mood atlases stay compatible.
    static func usesBlinkStrip(_ mood: Mood, kind: CompanionKind) -> Bool {
        kind == .dusk && mood == .happy
    }
    static func image(_ mood: Mood, kind: CompanionKind = .lavender) -> UIImage? {
        usesBlinkStrip(mood, kind: kind)
            ? frame(0, asset: "CompanionDuskBlink", columns: 6, rows: 1)
            : frame(mood.spriteIndex, asset: kind.asset, columns: 3, rows: 3)
    }
    // Match each resting portrait to the approved Happy animation's canvas,
    // silhouette envelope and planted baseline. Never scale an active reaction.
    static func displayImage(_ mood: Mood, kind: CompanionKind) -> UIImage? {
        if kind.hasMoodPoses { return registeredPortrait(mood, kind: kind) }
        let key = (directory?.path ?? "bundle") + "/display/" + kind.rawValue + "/" + mood.rawValue
        if let cached = cache.object(forKey: key as NSString) { return cached }
        guard let anchor = motionImage(.idle, frame: 0, kind: kind) else { return image(mood, kind: kind) }
        if mood == .happy { return anchor }
        guard let portrait = image(mood, kind: kind),
              let source = opaqueBounds(portrait), let target = opaqueBounds(anchor) else { return anchor }
        let scale = min(target.width / source.width, target.height / source.height)
        var rect = CGRect(x: target.midX - source.midX * scale,
                          y: target.maxY - source.maxY * scale,
                          width: portrait.size.width * scale, height: portrait.size.height * scale)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1; format.opaque = false; format.preferredRange = .standard
        let renderer = UIGraphicsImageRenderer(size: anchor.size, format: format)
        var result = renderer.image { _ in portrait.draw(in: rect) }
        // Fine fur can disappear below the alpha threshold when downsampled.
        // Register the rasterized outline too, always redrawing the original art.
        for _ in 0..<3 {
            guard let actual = opaqueBounds(result) else { break }
            if abs(actual.maxY - target.maxY) <= 1 && abs(actual.midX - target.midX) <= 1
                && min(abs(actual.width - target.width), abs(actual.height - target.height)) <= 1
                && actual.width <= target.width + 1 && actual.height <= target.height + 1 { break }
            let correction = min(target.width / actual.width, target.height / actual.height)
            rect = CGRect(x: target.midX - (actual.midX - rect.minX) * correction,
                          y: target.maxY - (actual.maxY - rect.minY) * correction,
                          width: rect.width * correction, height: rect.height * correction)
            result = renderer.image { _ in portrait.draw(in: rect) }
        }
        cache.setObject(result, forKey: key as NSString, cost: Int(anchor.size.width * anchor.size.height) * 4)
        return result
    }

    // Keep a few edge pixels of soft fur while removing the animation canvas gutters.
    static func widgetPortrait(_ friend: Companion) -> UIImage? {
        let key = ((directory?.path ?? "bundle") + "/widget/" + friend.kind.rawValue + "/" + friend.mood.rawValue) as NSString
        if let cached = cache.object(forKey: key) { return cached }
        guard let image = displayImage(friend.mood, kind: friend.kind), let cg = image.cgImage,
              let bounds = opaqueBounds(image) else { return nil }
        let rect = bounds.insetBy(dx: -4, dy: -4).intersection(CGRect(x: 0, y: 0, width: cg.width, height: cg.height))
        guard let crop = cg.cropping(to: rect) else { return image }
        let portrait = UIImage(cgImage: crop)
        cache.setObject(portrait, forKey: key, cost: crop.width * crop.height * 4)
        return portrait
    }

    static func opaqueBounds(_ image: UIImage) -> CGRect? {
        guard let cg = image.cgImage else { return nil }
        let width = cg.width, height = cg.height
        var bytes = [UInt8](repeating: 0, count: width * height * 4)
        return bytes.withUnsafeMutableBytes { buffer in
            guard let context = CGContext(data: buffer.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
            context.draw(cg, in: CGRect(x: 0, y: 0, width: width, height: height))
            let pixels = buffer.bindMemory(to: UInt8.self)
            var left = width, top = height, right = -1, bottom = -1
            for y in 0..<height {
                for x in 0..<width where pixels[(y * width + x) * 4 + 3] >= 32 {
                    left = min(left, x); right = max(right, x)
                    top = min(top, y); bottom = max(bottom, y)
                }
            }
            guard right >= left, bottom >= top else { return nil }
            return CGRect(x: left, y: top, width: right - left + 1, height: bottom - top + 1)
        }
    }

    static func touchImage(_ index: Int, kind: CompanionKind, mood: Mood = .happy) -> UIImage? {
        usesBlinkStrip(mood, kind: kind)
            ? frame(index, asset: "CompanionDuskBlink", columns: 6, rows: 1)
            : frame(index, asset: kind.touchAsset)
    }
    static func motionImage(_ motion: DotlingAnimation, frame index: Int, kind: CompanionKind = .dusk) -> UIImage? {
        if kind.hasMoodPoses {
            guard motion.moodPoseIndices.indices.contains(index) else { return nil }
            return moodPose(motion.moodPoseIndices[index], kind: kind, mood: .happy)
        }
        return frame(index, asset: motion.asset(for: kind), columns: motion.durations.count, rows: 1)
    }
    static func motionFrames(_ motion: DotlingAnimation, kind: CompanionKind, mood: Mood = .happy) -> [UIImage] {
        if kind.hasMoodPoses {
            var selected: [Int: UIImage] = [:]
            for index in Set(motion.moodPoseIndices) {
                guard let image = moodPose(index, kind: kind, mood: mood) else { return [] }
                selected[index] = image
            }
            return motion.moodPoseIndices.compactMap { selected[$0] }
        }
        switch mood {
        case .sick, .studious, .workingOut:
            func illustratedStrip(_ action: String) -> [UIImage] {
                let name = "\(kind.rawValue)-\(mood.rawValue)-\(action)"
                let url = MotionArtwork.url("MoodMotion/\(name).webp")
                return stripFrames(url: url, columns: 4)
            }
            var poses = illustratedStrip(motion.rawValue)
            guard poses.count == 4 else { return [] }
            if motion == .lookAround {
                let diagonals = illustratedStrip("lookDiagonal")
                guard diagonals.count == 4 else { return [] }
                poses.append(contentsOf: diagonals)
            } else {
                guard let rest = displayImage(mood, kind: kind) else { return [] }
                poses.append(rest)
            }
            return motion.illustratedPoseOrder.map { poses[$0] }
        default:
            return stripFrames(asset: motion.asset(for: kind), columns: motion.durations.count)
        }
    }
    // Portrait atlases also serve the widget. Only the app needs the moving poses.
    private static func registeredPortrait(_ mood: Mood, kind: CompanionKind) -> UIImage? {
        guard let cell = image(mood, kind: kind)?.cgImage,
              let crop = cell.cropping(to: CGRect(x: 64, y: 48, width: 384, height: 416))
        else { return nil }
        return UIImage(cgImage: crop)
    }

    private static func moodPose(_ index: Int, kind: CompanionKind, mood: Mood) -> UIImage? {
        if index == 0 { return registeredPortrait(mood, kind: kind) }
        let name = "\(kind.rawValue)-\(mood.rawValue)-\(index)"
        let key = ((directory?.path ?? "bundle") + "/MoodPoses/" + name) as NSString
        if let cached = cache.object(forKey: key) { return cached }
        let url = MotionArtwork.url("MoodPoses/\(name).webp")
        guard let url, let image = UIImage(contentsOfFile: url.path) else { return nil }
        cache.setObject(image, forKey: key, cost: 384 * 416 * 4)
        return image
    }

    private static func stripFrames(asset: String, columns: Int) -> [UIImage] {
        let url = MotionArtwork.url(asset + ".png")
        return stripFrames(url: url, columns: columns)
    }
    private static func stripFrames(url: URL?, columns: Int) -> [UIImage] {
        guard let url, let data = try? Data(contentsOf: url), let source = UIImage(data: data)?.cgImage,
              source.width % columns == 0 else { return [] }
        // ImageIO crops can retain a lazy PNG provider. Decode the whole strip
        // once so individual frames never re-read or re-decompress the file.
        guard let atlasContext = CGContext(data: nil, width: source.width, height: source.height,
                                           bitsPerComponent: 8, bytesPerRow: source.width * 4,
                                           space: CGColorSpaceCreateDeviceRGB(),
                                           bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return [] }
        atlasContext.draw(source, in: CGRect(x: 0, y: 0, width: source.width, height: source.height))
        guard let decoded = atlasContext.makeImage() else { return [] }
        let width = source.width / columns, height = source.height
        return (0..<columns).compactMap { index in
            guard let cell = decoded.cropping(to: CGRect(x: index * width, y: 0, width: width, height: height)),
                  let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                          bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                                          bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
            context.draw(cell, in: CGRect(x: 0, y: 0, width: width, height: height))
            return context.makeImage().map { UIImage(cgImage: $0) }
        }
    }
    static func eggImage(_ stage: EggStage, kind: CompanionKind? = nil) -> UIImage? {
        guard let asset = stage.asset(for: kind) else { return nil }
        return frame(stage.frame, asset: asset, columns: stage.columns, rows: 1)
    }
    static func eggFrames(kind: CompanionKind? = nil) -> [UIImage] {
        let waking = stripFrames(asset: "EggWakingStrip", columns: 6)
        let cracking = stripFrames(asset: "EggCrackingStrip", columns: 6)
        guard waking.count == 6, cracking.count == 6 else { return [] }
        guard let kind, let asset = EggStage.nest.asset(for: kind) else { return waking + cracking }
        let reveal = stripFrames(asset: asset, columns: 12)
        guard reveal.count == 12 else { return [] }
        return waking + cracking + reveal
    }
    private static func frame(_ index: Int, asset: String, columns: Int = 3, rows: Int = 2) -> UIImage? {
        guard (0..<(columns * rows)).contains(index) else { return nil }
        let key = (directory?.path ?? "bundle") + asset + "/\(columns)x\(rows)/\(index)"
        if let cached = cache.object(forKey: key as NSString) { return cached }
        let url = MotionArtwork.url(asset + ".png")
        guard let url, let data = try? Data(contentsOf: url), let source = UIImage(data: data)?.cgImage else { return nil }
        guard source.width % columns == 0, source.height % rows == 0 else { return nil }
        let width = source.width / columns, height = source.height / rows
        var crop = CGRect(x: (index % columns) * width, y: (index / columns) * height, width: width, height: height)
        var destination = CGRect(x: 0, y: 0, width: width, height: height)
        if let layout = (CompanionTouchLayout.frames[asset] ?? EggArtLayout.frames[asset])?[index] {
            crop = CGRect(x: layout[0], y: layout[1], width: layout[2], height: layout[3])
            let drawnWidth = layout[2] * layout[6], drawnHeight = layout[3] * layout[6]
            destination = CGRect(x: layout[4], y: CGFloat(height) - layout[5] - drawnHeight,
                                 width: drawnWidth, height: drawnHeight)
        }
        guard let cell = source.cropping(to: crop) else { return nil }
        guard let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        context.draw(cell, in: destination)
        guard let decoded = context.makeImage() else { return nil }
        let result = UIImage(cgImage: decoded)
        cache.setObject(result, forKey: key as NSString, cost: width * height * 4)
        return result
    }
}

struct CompanionView: View {
    var mood: Mood
    var kind: CompanionKind = .lavender
    var animate = false
    var allowMotionDownload = false
    @ViewBuilder var body: some View {
        if animate {
            DotlingAnimationView(kind: kind, mood: mood, allowMotionDownload: allowMotionDownload)
                .id(kind.rawValue + "/" + mood.rawValue)
        } else {
            Group {
                if let image = CompanionArt.displayImage(mood, kind: kind) {
                    Image(uiImage: image).resizable().scaledToFit()
                } else {
                    Image(systemName: "cloud.fill").resizable().scaledToFit().foregroundStyle(DotsStyle.lilac)
                }
            }
            .transaction { $0.animation = nil }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("Squishy companion, \(mood.statusPhrase)")
        }
    }
}

struct DotsProgress: View {
    var value: Double
    var total: Double = 1
    var label = "Progress"
    private var fraction: Double { total > 0 ? min(1, max(0, value / total)) : 0 }
    var body: some View {
        GeometryReader { geometry in
            ZStack(alignment: .leading) {
                Capsule().fill(DotsStyle.plum.opacity(0.12))
                Capsule().fill(DotsStyle.plum).frame(width: geometry.size.width * fraction)
            }
        }.frame(height: 6)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(label).accessibilityValue("\(Int(fraction * 100)) percent")
    }
}

struct MoodBadge: View {
    var mood: Mood
    var body: some View {
        Label(mood.title, systemImage: mood.symbol)
            .font(DotsStyle.round(13, weight: .semibold))
            .padding(.horizontal, 13).padding(.vertical, 8)
            .background(mood.color.opacity(0.25), in: Capsule())
            .foregroundStyle(DotsStyle.ink)
    }
}

struct HomeFriendWidgetView: View {
    let friend: Companion?
    var wide = false

    @ViewBuilder private func pet(_ friend: Companion) -> some View {
        if let portrait = CompanionArt.widgetPortrait(friend) {
            Image(uiImage: portrait).resizable().scaledToFit().accessibilityHidden(true)
        } else {
            CompanionView(mood: friend.mood, kind: friend.kind)
        }
    }

    var body: some View {
        Group {
            if let friend {
                let message = friend.widgetMessage(.home)
                if wide {
                    GeometryReader { geometry in
                        HStack(spacing: 8) {
                            pet(friend).frame(width: geometry.size.width * 0.54)
                                .frame(maxHeight: .infinity)
                            VStack(alignment: .leading, spacing: 4) {
                                Text(verbatim: friend.ownerName).font(DotsStyle.round(16, weight: .bold)).lineLimit(1)
                                Text(friend.mood.title).font(.caption).foregroundStyle(DotsStyle.muted)
                                if let message {
                                    Text(verbatim: message).font(DotsStyle.round(15, weight: .semibold))
                                        .lineLimit(3).minimumScaleFactor(0.85).padding(.top, 3)
                                }
                            }.frame(maxWidth: .infinity, alignment: .leading)
                        }
                    }
                } else {
                    VStack(spacing: 3) {
                        HStack(spacing: 4) {
                            Text(verbatim: friend.ownerName).font(DotsStyle.round(12, weight: .bold))
                            Spacer(minLength: 0)
                            Text(friend.mood.title).font(DotsStyle.round(10, weight: .semibold))
                                .foregroundStyle(DotsStyle.muted).layoutPriority(1)
                        }.lineLimit(1)
                        pet(friend).frame(maxWidth: .infinity, maxHeight: .infinity)
                        if let message {
                            Text(verbatim: message).font(DotsStyle.round(12, weight: .semibold))
                                .lineLimit(2).minimumScaleFactor(0.85).multilineTextAlignment(.center)
                                .fixedSize(horizontal: false, vertical: true)
                        }
                    }
                }
            } else {
                VStack(spacing: 8) {
                    Image(systemName: "person.2")
                    Text("Add a friend in Dotlings").font(DotsStyle.round(14, weight: .semibold))
                }.frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
        .padding(.horizontal, wide ? 14 : 11).padding(.vertical, 9)
        .foregroundStyle(DotsStyle.ink)
        .accessibilityElement(children: .combine)
    }
}

struct FriendWidgetView: View {
    var friend: Companion?
    var circular = false
    var inline = false
    var body: some View {
        if inline {
            Label(friend.map { "\(String($0.ownerName.prefix(10))) · \($0.widgetMessage(.inline) ?? $0.mood.title)" } ?? "Open Dotlings to add a friend", systemImage: friend?.mood.symbol ?? "heart")
                .font(.system(size: 12, weight: .medium, design: .rounded)).lineLimit(1)
        } else if circular {
            VStack(spacing: 1) {
                if let friend {
                    CompanionView(mood: friend.mood, kind: friend.kind).frame(width: 44, height: 44)
                        .overlay(alignment: .bottomTrailing) {
                            Image(systemName: friend.message == nil ? friend.mood.symbol : "bubble.left.fill").font(.system(size: 10, weight: .semibold))
                                .foregroundStyle(friend.mood.color)
                        }
                } else { Image(systemName: "person.2").font(.system(size: 20, weight: .medium)) }
                Text(friend?.ownerName ?? "Dotlings").font(.system(size: 10, weight: .semibold)).lineLimit(1)
            }.accessibilityLabel(friend.map { "\($0.ownerName) is \($0.mood.statusPhrase). \($0.message ?? "")" } ?? "No friend selected")
        } else if let friend, let message = friend.widgetMessage(.lock) {
            HStack(spacing: 6) {
                VStack(spacing: 0) {
                    CompanionView(mood: friend.mood, kind: friend.kind)
                        .frame(width: 41, height: 37).accessibilityHidden(true)
                    Text(friend.mood.title).font(.system(size: 10, weight: .semibold, design: .rounded))
                        .lineLimit(1).minimumScaleFactor(0.65).allowsTightening(true)
                }.frame(width: 49)
                VStack(alignment: .leading, spacing: 1) {
                    Text(friend.ownerName).font(.caption2.weight(.bold)).lineLimit(1)
                    ViewThatFits(in: .vertical) {
                        Text(verbatim: message).font(.system(size: 14, weight: .medium, design: .rounded))
                            .fixedSize(horizontal: false, vertical: true)
                        Text(verbatim: message).font(.system(size: 12, weight: .medium, design: .rounded)).lineLimit(2).minimumScaleFactor(0.85)
                    }
                }.frame(maxWidth: .infinity, alignment: .leading)
            }.accessibilityElement(children: .combine)
        } else if let friend {
            HStack(spacing: 8) {
                CompanionView(mood: friend.mood, kind: friend.kind).frame(width: 48, height: 48)
                VStack(alignment: .leading, spacing: 2) {
                    Text(friend.ownerName).font(.system(.headline, design: .rounded)).lineLimit(1)
                    Text(friend.mood.title).font(.caption).lineLimit(1).foregroundStyle(friend.mood.color)
                    Text(friend.updatedAt, style: .relative).font(.system(size: 9)).lineLimit(1)
                }
            }
            .accessibilityElement(children: .combine)
        } else {
            VStack(alignment: .leading, spacing: 3) {
                Label("A little closer", systemImage: "heart.fill").font(.headline)
                Text("Open Dotlings to add a friend").font(.caption)
            }
        }
    }
}

struct QuietPressStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.opacity(configuration.isPressed ? 0.75 : 1)
    }
}
