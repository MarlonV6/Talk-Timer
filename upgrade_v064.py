from pathlib import Path

p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()

def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.6.3 baseline: ' + a[:160])
    s = s.replace(a, b, 1)

# Read settings before any renderer is prepared. Preserve existing appearance,
# engine and records keys. Never persist running state or a one-shot retry arm.
change('    @Published var countdown = true { didSet { reset() } }', '''    @Published var countdown = TimerPreferencesV064.mode() == "countdown" { didSet { reset() } }
    private var changingModeV064 = false''')
change('    @Published var target = 10 { didSet { reset() } }', '''    @Published var target = TimerPreferencesV064.integer("target", 10, 1...180) {
        didSet { TimerPreferencesV064.put(target, "target"); reset() }
    }''')
change('    @Published var unlimited = false { didSet { reset() } }', '''    @Published var unlimited = TimerPreferencesV064.mode() == "laps" || TimerPreferencesV064.bool("unlimited", false) {
        didSet {
            if !changingModeV064 && !lapMode { TimerPreferencesV064.put(unlimited, "unlimited") }
            reset()
        }
    }''')
change('    @Published private(set) var lapMode = false', '    @Published private(set) var lapMode = TimerPreferencesV064.mode() == "laps"')
change('    private var previousUnlimited = false', '    private var previousUnlimited = TimerPreferencesV064.bool("unlimited", false)')
change('''              ["countdown", "up", "laps"].contains(value) else { return }
        reset()''', '''              ["countdown", "up", "laps"].contains(value) else { return }
        changingModeV064 = true
        defer { changingModeV064 = false }
        reset()''')
change('''        }
        tick()
    }

    private func saveLapsV063()''', '''        }
        TimerPreferencesV064.put(timerModeV063, "mode")
        TimerPreferencesV064.put(lapMode ? previousUnlimited : unlimited, "unlimited")
        tick()
    }

    private func saveLapsV063()''')
# Previously transient appearance controls. Write on every user change;
# no observer runs during stored-property initialization.
for name, old, new in [
    ('experimentalRing', 'true', 'TimerPreferencesV064.bool("experimentalRing", true)'),
    ('cleanStyle', '1', 'TimerPreferencesV064.integer("cleanStyle", 1, 0...2)'),
    ('advancedControlStyle', '-1', 'TimerPreferencesV064.integer("advancedControlStyle", -1, -1...2)'),
    ('advancedAspect', '"4:3"', 'TimerPreferencesV064.choice("advancedAspect", "4:3", ["4:3", "16:9", "1:1", "3:1"])'),
    ('advancedDigitScale', '1.0', 'TimerPreferencesV064.decimal("advancedDigitScale", 1.0, 0.65...1.35)'),
    ('advancedRingScale', '1.0', 'TimerPreferencesV064.decimal("advancedRingScale", 1.0, 0.5...2.0)'),
]:
    change(f'    @Published var {name} = {old}\n', f'    @Published var {name} = {new} {{ didSet {{ TimerPreferencesV064.put({name}, "{name}") }} }}\n')
# Restore appearance defaults explicitly, including engine-specific options.
# The selected timer mode, duration, and all timing records remain untouched.
change('''        if canRestoreDefaults && engine != "Hybrid" { selectEngine("Hybrid") }''', '''        experimentalRing = true
        cleanStyle = 1
        advancedControlStyle = -1
        advancedAspect = "4:3"
        advancedDigitScale = 1.0
        advancedRingScale = 1.0
        hybridPlaybackControls = false
        UserDefaults.standard.set(false, forKey: "hybridPlaybackControlsV057")
        if canRestoreDefaults { selectEngine("Hybrid") }''')
change('''struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel''', '''struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel
    @State private var confirmAppearanceResetV064 = false''')
change('Button("Restore appearance defaults", role: .destructive) { model.restoreAppearance() }.disabled(!model.canRestoreDefaults)', 'Button("Restore appearance defaults", role: .destructive) { confirmAppearanceResetV064 = true }.disabled(!model.canRestoreDefaults)')
change('            }.navigationTitle("Appearance").toolbar', '''            }.confirmationDialog("Restore appearance defaults?", isPresented: $confirmAppearanceResetV064, titleVisibility: .visible) {
                Button("Restore defaults", role: .destructive) {
                    if model.canRestoreDefaults { model.restoreAppearance() }
                }
                Button("Cancel", role: .cancel) { }
            } message: { Text("Your timer mode, duration and timing records will be kept.") }
            .navigationTitle("Appearance").toolbar''')
change('Text("Silent • V0.6.3")', 'Text("Silent • V0.6.4")')

s += '''

// Stable UserDefaults keys are independent of future app version numbers.
private enum TimerPreferencesV064 {
    private static func key(_ name: String) -> String { "talkTimer.preference." + name }
    static func put(_ value: Any, _ name: String) { UserDefaults.standard.set(value, forKey: key(name)) }
    static func bool(_ name: String, _ fallback: Bool) -> Bool {
        UserDefaults.standard.object(forKey: key(name)) as? Bool ?? fallback
    }
    static func integer(_ name: String, _ fallback: Int, _ range: ClosedRange<Int>) -> Int {
        guard let n = UserDefaults.standard.object(forKey: key(name)) as? Int, range.contains(n) else { return fallback }
        return n
    }
    static func decimal(_ name: String, _ fallback: Double, _ range: ClosedRange<Double>) -> Double {
        guard let n = UserDefaults.standard.object(forKey: key(name)) as? Double, n.isFinite, range.contains(n) else { return fallback }
        return n
    }
    static func choice(_ name: String, _ fallback: String, _ options: [String]) -> String {
        guard let value = UserDefaults.standard.string(forKey: key(name)), options.contains(value) else { return fallback }
        return value
    }
    static func mode() -> String { choice("mode", "countdown", ["countdown", "up", "laps"]) }
}
'''
for a, b in [("MARKETING_VERSION: '0.6.3'", "MARKETING_VERSION: '0.6.4'"), ("CURRENT_PROJECT_VERSION: '17'", "CURRENT_PROJECT_VERSION: '18'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)
p.write_text(s)
project.write_text(t)
print('Applied V0.6.4: persistent timer mode, duration and floating appearance')
