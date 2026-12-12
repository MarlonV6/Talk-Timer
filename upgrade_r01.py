from pathlib import Path
p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()
def change(a,b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5.7 baseline: '+a[:120])
    s = s.replace(a,b,1)
change('import SwiftUI\n','import SwiftUI\nimport AppIntents\n')
change('    private func tick() {', '''    // Weak reference to the actual live model, never a new timer instance.
    private static weak var shortcutModel: TimerModel?

    @MainActor static func resetLiveHybridFromShortcut() throws {
        guard let model = shortcutModel, model.configuredEngine == "Hybrid",
              model.floatingActive, model.pip?.isPictureInPictureActive == true else {
            throw ResearchResetError.noLiveHybrid
        }
        model.reset()
        model.logPiP("Research shortcut reset applied; paused and ready")
    }

    private func tick() {
        Self.shortcutModel = self''')
change('Text("Silent • V0.5.7")','Text("Silent • V0.5.8 R0.1")')
s += '''

// R0.1: app-process-only proof of concept. No widget extension or app group.
private enum ResearchResetError: LocalizedError {
    case noLiveHybrid
    var errorDescription: String? {
        "No live Hybrid floating timer is available. No timer was reset."
    }
}

struct ResetLiveTalkTimerIntent: AppIntent {
    static var title: LocalizedStringResource = "Reset Floating Talk Timer"
    static var description = IntentDescription("Reset the active Hybrid floating timer and leave it paused.")
    static var openAppWhenRun: Bool = false

    @MainActor func perform() async throws -> some IntentResult {
        try TimerModel.resetLiveHybridFromShortcut()
        return .result()
    }
}

struct TalkTimerResearchShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: ResetLiveTalkTimerIntent(),
                    phrases: ["Reset timer in \\( .applicationName)"],
                    shortTitle: "Reset Timer", systemImageName: "arrow.counterclockwise")
    }
}
'''.replace('\\( .applicationName)', '\\(.applicationName)')
for a,b in [("MARKETING_VERSION: '0.5.7'", "MARKETING_VERSION: '0.5.8'"), ("CURRENT_PROJECT_VERSION: '12'", "CURRENT_PROJECT_VERSION: '13'")]:
    if t.count(a)!=1: raise SystemExit('Unexpected project version: '+a)
    t=t.replace(a,b,1)
p.write_text(s); project.write_text(t)
print('Applied R0.1 background reset experiment; rendering unchanged')
