from pathlib import Path

p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()

def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit(f'Unexpected V0.6.5 baseline ({s.count(a)}): {a[:130]}')
    s = s.replace(a, b, 1)

# Use the existing app-process live model, not a new clock or widget.
# Foreground-only, bounded readiness wait and one submission per invocation.
change('    private static weak var shortcutModel: TimerModel?', r'''    private static weak var shortcutModel: TimerModel?
    @MainActor private static var launchInProgressV066 = false

    @MainActor static func launchFloatingV066() async throws {
        guard !launchInProgressV066 else { throw LaunchFloatingErrorV066.busy }
        launchInProgressV066 = true
        defer { launchInProgressV066 = false }

        // Cold start: wait for the existing model's tick and active app.
        var live: TimerModel?
        for _ in 0..<40 {
            try Task.checkCancellation()
            if let model = shortcutModel, UIApplication.shared.applicationState == .active {
                live = model
                break
            }
            try await Task.sleep(nanoseconds: 200_000_000)
        }
        guard let model = live else { throw LaunchFloatingErrorV066.notReady }
        model.logPiP("Launch shortcut requested; clock unchanged")

        // Don’t change an active non-Hybrid session or an in-progress talk.
        if model.engine != "Hybrid" || model.configuredEngine != "Hybrid" {
            guard model.canRestoreDefaults, !model.running,
                  model.elapsed == 0, model.accumulated == 0, model.start == nil,
                  model.pip?.isPictureInPictureActive != true else {
                throw LaunchFloatingErrorV066.otherEngine
            }
            model.selectEngine("Hybrid")
        }

        var submitted = false
        var stable = 0
        var readyController: AVPictureInPictureController?
        // A manual start already under way may finish, but must not be retried.
        var observedOpening = model.opening
        for _ in 0..<50 {
            try Task.checkCancellation()
            guard shortcutModel === model,
                  model.engine == "Hybrid", model.configuredEngine == "Hybrid" else {
                throw LaunchFloatingErrorV066.notReady
            }

            if model.floatingActive, model.pip?.isPictureInPictureActive == true {
                model.logPiP("Launch shortcut confirmed active Hybrid; clock unchanged")
                return
            }
            // The system may temporarily mark the app inactive during its
            // opening animation. Only require foreground before submission.
            if !submitted && !observedOpening && !model.opening &&
                UIApplication.shared.applicationState != .active {
                throw LaunchFloatingErrorV066.inactive
            }
            if model.opening {
                observedOpening = true
                stable = 0
                readyController = nil
            } else if submitted || observedOpening {
                // Allow the delegate to publish active state, but do not reopen.
                if model.pip?.isPictureInPictureActive != true {
                    model.logPiP("Launch shortcut: opening ended without active PiP")
                    throw LaunchFloatingErrorV066.notReady
                }
            } else if !model.floatingActive, let controller = model.pip,
                      controller.isPictureInPicturePossible,
                      !controller.isPictureInPictureSuspended,
                      !controller.isPictureInPictureActive {
                stable = readyController === controller ? stable + 1 : 1
                readyController = controller
                if stable >= 2 {
                    model.possible = true
                    submitted = true
                    model.logPiP("Launch shortcut: submitting one Hybrid start")
                    model.float()
                }
            } else {
                stable = 0
                readyController = nil
            }
            try await Task.sleep(nanoseconds: 200_000_000)
        }
        model.logPiP("Launch shortcut timed out; clock unchanged")
        throw LaunchFloatingErrorV066.notReady
    }''')

change('struct TalkTimerResearchShortcuts: AppShortcutsProvider {', r'''private enum LaunchFloatingErrorV066: LocalizedError {
    case busy, notReady, otherEngine, inactive
    var errorDescription: String? {
        switch self {
        case .busy: return "A floating timer launch is already in progress."
        case .notReady: return "The floating timer was not ready. Open Talk Timer and try the floating button manually."
        case .otherEngine: return "Finish or close the other timer session before launching Hybrid. No timer was reset."
        case .inactive: return "Talk Timer left the foreground before the floating window was confirmed. Try again in the app."
        }
    }
}

struct LaunchFloatingTalkTimerIntent: AppIntent {
    static var title: LocalizedStringResource = "Launch Floating Talk Timer"
    static var description = IntentDescription("Open Talk Timer and show the Hybrid floating window without starting, pausing or resetting the clock.")
    static var openAppWhenRun: Bool = true
    @available(iOS 26.0, *)
    static var supportedModes: IntentModes { [.foreground(.immediate)] }

    @MainActor func perform() async throws -> some IntentResult {
        try await TimerModel.launchFloatingV066()
        return .result()
    }
}

struct TalkTimerResearchShortcuts: AppShortcutsProvider {''')
change('shortTitle: "Lap", systemImageName: "stopwatch.fill")', r'''shortTitle: "Lap", systemImageName: "stopwatch.fill")
        AppShortcut(intent: LaunchFloatingTalkTimerIntent(),
                    phrases: ["Launch floating timer in \(.applicationName)"],
                    shortTitle: "Launch Timer", systemImageName: "timer")''')
change('Text("Silent • V0.6.5")', 'Text("Silent • V0.6.6")')

for a,b in [("MARKETING_VERSION: '0.6.5'", "MARKETING_VERSION: '0.6.6'"),
            ("CURRENT_PROJECT_VERSION: '19'", "CURRENT_PROJECT_VERSION: '20'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)

p.write_text(s)
project.write_text(t)
print('Applied V0.6.6: foreground floating timer launch shortcut')
