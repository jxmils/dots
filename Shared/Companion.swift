import Foundation

enum Mood: String, Codable, CaseIterable, Identifiable {
    case happy, calm, sleepy, sad, overwhelmed, focused, sick, studious, workingOut
    var id: String { rawValue }
    var title: String {
        switch self {
        case .happy: "Happy"
        case .calm: "Calm"
        case .sleepy: "Sleepy"
        case .sad: "A little low"
        case .overwhelmed: "Overwhelmed"
        case .focused: "Focused"
        case .sick: "Sick"
        case .studious: "Studious"
        case .workingOut: "Working Out"
        }
    }
    var symbol: String {
        switch self {
        case .happy: "sun.max.fill"
        case .calm: "leaf.fill"
        case .sleepy: "moon.fill"
        case .sad: "cloud.drizzle.fill"
        case .overwhelmed: "wind"
        case .focused: "sparkle"
        case .sick: "thermometer.medium"
        case .studious: "book.fill"
        case .workingOut: "dumbbell.fill"
        }
    }
    var reassurance: String {
        switch self {
        case .happy: "A little sunshine, shared."
        case .calm: "Nothing to rush. Just be here."
        case .sleepy: "Small creature. Big need for a nap."
        case .sad: "You don't have to be sunshine today."
        case .overwhelmed: "One tiny thing at a time."
        case .focused: "In your own little world."
        case .sick: "Take it easy today."
        case .studious: "One page at a time."
        case .workingOut: "Moving at your own pace."
        }
    }
    var statusPhrase: String { self == .workingOut ? "working out" : "feeling " + title.lowercased() }
    // Older versions can read this mood from an encrypted friend card.
    var legacySharingMood: Mood {
        switch self {
        case .sick: .sleepy
        case .studious: .focused
        case .workingOut: .happy
        default: self
        }
    }
    var spriteIndex: Int { Self.allCases.firstIndex(of: self)! }
}

enum CompanionKind: String, Codable, CaseIterable, Identifiable {
    case lavender, blue, pillow
    case pebble, sprout, twinkle, pudding, bean, ember, moss, luna, bubble, snow, sunny, dusk, petal, nimbus, toast, puff, ripple
    case onion, cumulus, bonsai, droplet, drizzle, storm, bowling, coffee, coconut
    case bao, frond, prickle, wisp, clover, teddy, miette

    var hasMoodPoses: Bool {
        switch self {
        // Only the original collection uses independently painted action strips.
        case .lavender, .blue, .pillow, .pebble, .sprout, .twinkle, .pudding, .bean,
             .ember, .moss, .luna, .bubble, .snow, .sunny, .dusk, .petal, .nimbus, .toast,
             .puff, .ripple, .onion, .cumulus, .bonsai, .droplet, .drizzle, .storm,
             .bowling, .coffee, .coconut: false
        default: true
        }
    }
    var id: String { rawValue }
    var title: String {
        switch self {
        case .lavender: "Lilac"; case .blue: "Sky"; case .pillow: "Cloud"
        default: rawValue.prefix(1).uppercased() + rawValue.dropFirst()
        }
    }
    var defaultName: String {
        switch self {
        case .onion: "Ollie"; case .cumulus: "Floss"; case .bonsai: "Bonsy"
        case .droplet: "Dew"; case .drizzle: "Pitter"; case .storm: "Zippy"
        case .bowling: "Rollie"; case .coffee: "Mocha"; case .coconut: "Coco"
        default: title
        }
    }
    var touchAsset: String { asset.replacingOccurrences(of: "Atlas", with: "TouchAtlas") }
    var asset: String {
        switch self {
        case .lavender: "CompanionAtlas"; case .blue: "CompanionBlueAtlas"; case .pillow: "CompanionPillowAtlas"
        default: "Companion" + title + "Atlas"
        }
    }
}

struct Companion: Codable, Identifiable, Equatable {
    var id: String
    var ownerName: String
    var petName: String
    var mood: Mood
    var updatedAt: Date
    var kind: CompanionKind = .lavender
    // Shared records keep their zone identity so invitations never expose a public directory.
    var zoneName: String?
    var zoneOwner: String?
    var recordName: String?
    var message: String?

    enum WidgetMessageSpace {
        case home, lock, inline

        var limits: (words: Int, characters: Int) {
            switch self {
            case .home: (5, 28)
            case .lock: (4, 22)
            case .inline: (2, 12)
            }
        }
    }

    func widgetMessage(_ space: WidgetMessageSpace) -> String? {
        guard let text = Self.cleanMessage(message) else { return nil }
        let limits = space.limits
        let words = text.split(separator: " ")
        if words.count <= limits.words && text.count <= limits.characters { return text }
        var preview = ""
        for word in words.prefix(limits.words) {
            let candidate = preview.isEmpty ? String(word) : preview + " " + word
            if candidate.count >= limits.characters { break }
            preview = candidate
        }
        if preview.isEmpty { preview = String(words[0].prefix(limits.characters - 1)) }
        return preview + "…"
    }

    static let messageLimit = 40

    static func cleanMessage(_ text: String?) -> String? {
        guard let text else { return nil }
        let singleLine = text.split(whereSeparator: \.isWhitespace).joined(separator: " ")
        let result = String(singleLine.prefix(messageLimit)).trimmingCharacters(in: .whitespaces)
        return result.isEmpty ? nil : result
    }
}

enum TestBuild {
    static var hasLocalTools: Bool {
        #if DEBUG
        return true
        #else
        return Bundle.main.appStoreReceiptURL?.lastPathComponent == "sandboxReceipt"
        #endif
    }
}

// Local-only test data. Never published to CloudKit or added on a fresh install.
enum TestFriend {
    static let id = "dotlings-local-test-friend"
    static let interval: TimeInterval = 5
    static var available: Bool { TestBuild.hasLocalTools }

    static func companion(startedAt: Date, now: Date) -> Companion {
        let step = floor(max(0, now.timeIntervalSince(startedAt)) / interval)
        let mood = Mood.allCases[Int(step.truncatingRemainder(dividingBy: Double(Mood.allCases.count)))]
        return Companion(id: id, ownerName: "Test friend", petName: "Sky", mood: mood,
                         updatedAt: startedAt.addingTimeInterval(step * interval), kind: .blue)
    }
}

enum WidgetMode: String, Codable, CaseIterable, Identifiable {
    case latest, pinned
    var id: String { rawValue }
    var title: String { self == .latest ? "Latest friend mood" : "Pinned friend" }
}

struct SeenMood: Codable, Equatable {
    let mood: Mood
    let date: Date
    init(_ friend: Companion) { mood = friend.mood; date = friend.updatedAt }
}

struct CircleState: Codable, Equatable {
    // Only the app advances this cursor. Widget refreshes can update the same friends independently.
    var alertHistory: [String: SeenMood]?
    mutating func enableMoodAlerts() {
        alertHistory = [:]
        for friend in friends where friend.id != TestFriend.id { alertHistory?[friend.id] = SeenMood(friend) }
    }
    mutating func moodChanges(in received: [Companion], fromLinks: Bool) -> [Companion] {
        guard var history = alertHistory else { return [] }
        let ids = Set(received.map(\.id))
        history = history.filter { $0.key.hasPrefix("friend:") != fromLinks || ids.contains($0.key) }
        var changed: [Companion] = []
        for friend in received where friend.id != TestFriend.id {
            if let prior = history[friend.id] {
                guard friend.updatedAt > prior.date else { continue }
                if prior.mood != friend.mood { changed.append(friend) }
            }
            history[friend.id] = SeenMood(friend)
        }
        alertHistory = history
        return changed
    }
    var linkConnected = false
    var linkPublishing = false
    var sharingEnabled: Bool { cloudEnabled || linkConnected }
    var cloudEnabled = false
    var companion: Companion?
    var friends: [Companion] = []
    var pinnedFriendID: String?
    var friendOrder: [String] = []
    var widgetMode: WidgetMode = .latest
    var lastSyncedAt: Date?
    var testFriendStartedAt: Date?
    var collection = CollectionProgress()

    init(cloudEnabled: Bool = false, companion: Companion? = nil, friends: [Companion] = [], pinnedFriendID: String? = nil,
         widgetMode: WidgetMode = .latest, lastSyncedAt: Date? = nil, collection: CollectionProgress = CollectionProgress()) {
        self.cloudEnabled = cloudEnabled; self.companion = companion; self.friends = friends
        self.pinnedFriendID = pinnedFriendID; self.widgetMode = widgetMode; self.lastSyncedAt = lastSyncedAt
        self.collection = collection
        if let companion {
            if self.collection.selectedWithPurchase != true && !self.collection.owned.contains(companion.kind) { self.collection.owned.append(companion.kind) }
            if self.collection.names[companion.kind.rawValue] == nil { self.collection.names[companion.kind.rawValue] = companion.petName }
        }
    }

    private enum CodingKeys: String, CodingKey { case alertHistory, linkConnected, linkPublishing, cloudEnabled, companion, friends, pinnedFriendID, widgetMode, lastSyncedAt, collection, testFriendStartedAt, friendOrder }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        alertHistory = try c.decodeIfPresent([String: SeenMood].self, forKey: .alertHistory)
        linkConnected = try c.decodeIfPresent(Bool.self, forKey: .linkConnected) ?? false
        linkPublishing = try c.decodeIfPresent(Bool.self, forKey: .linkPublishing) ?? false
        cloudEnabled = try c.decodeIfPresent(Bool.self, forKey: .cloudEnabled) ?? false
        companion = try c.decodeIfPresent(Companion.self, forKey: .companion)
        friends = try c.decodeIfPresent([Companion].self, forKey: .friends) ?? []
        pinnedFriendID = try c.decodeIfPresent(String.self, forKey: .pinnedFriendID)
        widgetMode = try c.decodeIfPresent(WidgetMode.self, forKey: .widgetMode) ?? .latest
        lastSyncedAt = try c.decodeIfPresent(Date.self, forKey: .lastSyncedAt)
        friendOrder = try c.decodeIfPresent([String].self, forKey: .friendOrder) ?? []
        testFriendStartedAt = try c.decodeIfPresent(Date.self, forKey: .testFriendStartedAt)
        collection = try c.decodeIfPresent(CollectionProgress.self, forKey: .collection) ?? CollectionProgress()
        if let companion {
            if collection.selectedWithPurchase != true && !collection.owned.contains(companion.kind) { collection.owned.append(companion.kind) }
            if collection.names[companion.kind.rawValue] == nil { collection.names[companion.kind.rawValue] = companion.petName }
        }
    }

    var latestFriends: [Companion] {
        friends.sorted { $0.updatedAt == $1.updatedAt ? $0.id < $1.id : $0.updatedAt > $1.updatedAt }
    }
    var sortedFriends: [Companion] {
        var remaining = latestFriends
        var ordered: [Companion] = []
        for id in friendOrder {
            if let index = remaining.firstIndex(where: { $0.id == id }) {
                ordered.append(remaining.remove(at: index))
            }
        }
        return ordered + remaining
    }
    mutating func arrangeFriends(_ ids: [String]) {
        let existing = Set(friends.map(\.id))
        var seen = Set<String>()
        friendOrder = (ids + sortedFriends.map(\.id)).filter { existing.contains($0) && seen.insert($0).inserted }
    }
    func friendOrder(moving id: String, relativeTo target: String, after: Bool) -> [String]? {
        var ids = sortedFriends.map(\.id)
        guard id != target, let source = ids.firstIndex(of: id), ids.contains(target) else { return nil }
        ids.remove(at: source)
        guard let destination = ids.firstIndex(of: target) else { return nil }
        ids.insert(id, at: destination + (after ? 1 : 0))
        return ids
    }
    func widgetFriend(mode: WidgetMode? = nil, friendID: String? = nil) -> Companion? {
        if let friendID { return friends.first { $0.id == friendID } }
        switch mode ?? widgetMode {
        case .latest: return latestFriends.first
        case .pinned: return friends.first { $0.id == pinnedFriendID }
        }
    }
    mutating func enableTestFriend(at now: Date) {
        guard testFriendStartedAt == nil else { return }
        testFriendStartedAt = now
        updateTestFriend(at: now)
    }
    @discardableResult mutating func updateTestFriend(at now: Date) -> Bool {
        guard let start = testFriendStartedAt else { return false }
        let friend = TestFriend.companion(startedAt: start, now: now)
        if friends.first(where: { $0.id == TestFriend.id }) == friend { return false }
        friends.removeAll { $0.id == TestFriend.id }
        friends.append(friend)
        if !friendOrder.isEmpty && !friendOrder.contains(friend.id) { friendOrder.append(friend.id) }
        return true
    }
    mutating func receiveFriends(_ received: [Companion], fromLinks: Bool, at now: Date) {
        let otherFriends = friends.filter { $0.id.hasPrefix("friend:") != fromLinks }
        receiveFriends(received + otherFriends, at: now)
    }

    mutating func receiveFriends(_ received: [Companion], at now: Date) {
        let hasArrangement = !friendOrder.isEmpty
        friends = received.filter { $0.id != TestFriend.id }
        updateTestFriend(at: now)
        let currentIDs = Set(friends.map(\.id))
        friendOrder.removeAll { !currentIDs.contains($0) }
        if hasArrangement { arrangeFriends(friendOrder) }
        if !friends.contains(where: { $0.id == pinnedFriendID }) { pinnedFriendID = nil }
    }
    mutating func removeFriend(_ id: String) {
        alertHistory?.removeValue(forKey: id)
        if id == TestFriend.id { testFriendStartedAt = nil }
        friends.removeAll { $0.id == id }
        friendOrder.removeAll { $0 == id }
        if pinnedFriendID == id { pinnedFriendID = nil }
    }
}

enum DotsConfig {
    static let group = "group.com.jasonmiller.dots"
    static let container = "iCloud.com.jasonmiller.dots"
    static let widgetKind = "FriendMood"
}

final class CircleStore {
    let url: URL
    init(root: URL? = nil) {
        let directory = root
            ?? FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: DotsConfig.group)
            ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Dots")
        url = directory.appendingPathComponent("circle.json")
    }
    func load() throws -> CircleState {
        try loadIfPresent() ?? CircleState()
    }
    func loadIfPresent() throws -> CircleState? {
        do { return try JSONDecoder().decode(CircleState.self, from: Data(contentsOf: url)) }
        catch let error as CocoaError where error.code == .fileReadNoSuchFile { return nil }
    }
    func save(_ state: CircleState) throws {
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try JSONEncoder().encode(state).write(to: url, options: .atomic)
    }
}
