from pathlib import Path
p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()
def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.6.0 baseline: ' + a[:150])
    s = s.replace(a, b, 1)

change('    @MainActor static func toggleLiveHybridFromShortcut() throws {', r'''    @Published private(set) var talkCheckpoints: [TalkCheckpoint] = []
    @Published private(set) var previousTalkCheckpoints: [TalkCheckpoint] = []

    @MainActor static func checkpointLiveHybridFromShortcut() throws {
        guard let model = shortcutModel, model.configuredEngine == "Hybrid",
              model.floatingActive, model.pip?.isPictureInPictureActive == true else {
            throw ResearchResetError.noLiveHybrid
        }
        // Sample the same clock used by the displayed timer, without toggling it.
        model.tick()
        let seconds = max(0, Int(model.elapsed))
        guard seconds > 0 else { throw TalkCheckpointError.notStarted }
        let previous = model.talkCheckpoints.last?.elapsed ?? 0
        guard seconds > previous else { throw TalkCheckpointError.duplicate }
        let remaining = (!model.countdown && model.unlimited) ? nil : Int(model.target * 60) - seconds
        model.talkCheckpoints.append(TalkCheckpoint(elapsed: seconds,
                                                    segment: seconds - previous,
                                                    remaining: remaining))
    }

    private func archiveTalkCheckpoints() {
        if !talkCheckpoints.isEmpty {
            previousTalkCheckpoints = talkCheckpoints
            talkCheckpoints.removeAll()
        }
    }

    @MainActor static func toggleLiveHybridFromShortcut() throws {''')
change('    func reset() { start = nil; accumulated = 0; running = false; elapsed = 0; tick(); pip?.invalidatePlaybackState() }',
       '    func reset() { archiveTalkCheckpoints(); start = nil; accumulated = 0; running = false; elapsed = 0; tick(); pip?.invalidatePlaybackState() }')
change('                Section("PiP diagnostics") {', '''                Section("Talk checkpoints") {
                    TalkCheckpointReview(title: "Current talk", points: model.talkCheckpoints)
                    if !model.previousTalkCheckpoints.isEmpty {
                        TalkCheckpointReview(title: "Previous talk", points: model.previousTalkCheckpoints)
                    }
                    Text("Use the Record Floating Talk Checkpoint shortcut during your talk. Reset starts a new list and retains the previous nonempty list until the app is closed.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Section("PiP diagnostics") {''')
change('struct TalkTimerResearchShortcuts: AppShortcutsProvider {', r'''private struct TalkCheckpoint: Identifiable {
    let id = UUID()
    let elapsed: Int
    let segment: Int
    let remaining: Int?
    static func time(_ seconds: Int) -> String {
        let n = abs(seconds)
        return (seconds < 0 ? "−" : "") + String(format: "%02d:%02d", n / 60, n % 60)
    }
}

private enum TalkCheckpointError: LocalizedError {
    case notStarted, duplicate
    var errorDescription: String? {
        switch self {
        case .notStarted: return "Start the timer before recording a checkpoint."
        case .duplicate: return "No additional elapsed time since the last checkpoint."
        }
    }
}

private struct TalkCheckpointReview: View {
    let title: String
    let points: [TalkCheckpoint]
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title).font(.headline)
            if points.isEmpty {
                Text("No checkpoints yet").foregroundStyle(.secondary)
            } else {
                ForEach(Array(points.enumerated()), id: \.element.id) { index, point in
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Checkpoint \(index + 1)").font(.subheadline.weight(.semibold))
                        Text("Elapsed \(TalkCheckpoint.time(point.elapsed))  •  Section \(TalkCheckpoint.time(point.segment))")
                            .monospacedDigit().font(.subheadline)
                        if let remaining = point.remaining {
                            Text(remaining < 0 ? "Overtime \(TalkCheckpoint.time(-remaining))" : "Remaining \(TalkCheckpoint.time(remaining))")
                                .monospacedDigit().font(.caption).foregroundStyle(.secondary)
                        }
                    }.padding(.vertical, 3)
                }
            }
        }
    }
}

struct RecordLiveTalkCheckpointIntent: AppIntent {
    static var title: LocalizedStringResource = "Record Floating Talk Checkpoint"
    static var description = IntentDescription("Record elapsed and section timing without stopping the active Hybrid timer.")
    static var openAppWhenRun: Bool = false
    @MainActor func perform() async throws -> some IntentResult {
        try TimerModel.checkpointLiveHybridFromShortcut()
        return .result()
    }
}

struct TalkTimerResearchShortcuts: AppShortcutsProvider {''')
# Model publishes the records to the existing settings view.
# Internal visibility is required for the published properties.
s = s.replace('private struct TalkCheckpoint: Identifiable', 'struct TalkCheckpoint: Identifiable', 1)
change('shortTitle: "Start or Pause", systemImageName: "playpause.fill")', r'''shortTitle: "Start or Pause", systemImageName: "playpause.fill")
        AppShortcut(intent: RecordLiveTalkCheckpointIntent(),
                    phrases: ["Record checkpoint in \(.applicationName)"],
                    shortTitle: "Checkpoint", systemImageName: "flag.fill")''')
change('Text("Silent • V0.6.0")', 'Text("Silent • V0.6.1")')
for a,b in [("MARKETING_VERSION: '0.6.0'", "MARKETING_VERSION: '0.6.1'"), ("CURRENT_PROJECT_VERSION: '14'", "CURRENT_PROJECT_VERSION: '15'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: '+a)
    t = t.replace(a,b,1)
p.write_text(s)
project.write_text(t)
print('Applied V0.6.1: silent checkpoints and timing review')
