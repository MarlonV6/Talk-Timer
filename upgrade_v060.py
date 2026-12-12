from pathlib import Path
p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()
def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected R0.1 baseline: ' + a[:120])
    s = s.replace(a, b, 1)
# Use the same live model and guard as the device-tested reset action.
change('    @MainActor static func resetLiveHybridFromShortcut() throws {', '''    @MainActor static func toggleLiveHybridFromShortcut() throws {
        guard let model = shortcutModel, model.configuredEngine == "Hybrid",
              model.floatingActive, model.pip?.isPictureInPictureActive == true else {
            throw ResearchResetError.noLiveHybrid
        }
        model.toggle()
        model.pip?.invalidatePlaybackState()
        model.logPiP("Shortcut toggle applied: " + (model.running ? "running" : "paused"))
    }

    @MainActor static func resetLiveHybridFromShortcut() throws {''')
change('struct TalkTimerResearchShortcuts: AppShortcutsProvider {', '''struct ToggleLiveTalkTimerIntent: AppIntent {
    static var title: LocalizedStringResource = "Start or Pause Floating Talk Timer"
    static var description = IntentDescription("Start, pause or resume the active Hybrid floating timer without opening the app.")
    static var openAppWhenRun: Bool = false

    @MainActor func perform() async throws -> some IntentResult {
        try TimerModel.toggleLiveHybridFromShortcut()
        return .result()
    }
}

struct TalkTimerResearchShortcuts: AppShortcutsProvider {''')
change('shortTitle: "Reset Timer", systemImageName: "arrow.counterclockwise")', '''shortTitle: "Reset Timer", systemImageName: "arrow.counterclockwise")
        AppShortcut(intent: ToggleLiveTalkTimerIntent(),
                    phrases: ["Start or pause timer in \\(.applicationName)"],
                    shortTitle: "Start or Pause", systemImageName: "playpause.fill")''')
change('No live Hybrid floating timer is available. No timer was reset.', 'No live Hybrid floating timer is available. No timer was changed.')
change('Text("Silent • V0.5.8 R0.1")', 'Text("Silent • V0.6.0")')
for a,b in [("MARKETING_VERSION: '0.5.8'", "MARKETING_VERSION: '0.6.0'"), ("CURRENT_PROJECT_VERSION: '13'", "CURRENT_PROJECT_VERSION: '14'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: '+a)
    t = t.replace(a,b,1)
p.write_text(s)
project.write_text(t)
print('Applied V0.6.0: background start/pause/resume; reset preserved')
