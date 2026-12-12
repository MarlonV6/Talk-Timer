from pathlib import Path
import re

p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()

def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.6.1 baseline: ' + a[:160])
    s = s.replace(a, b, 1)

# Hybrid is the initial engine; explicit user choices survive launches.
change('    @Published var engine = "Standard"', '''    @Published var engine = TimerModel.savedEngineV062() {
        didSet { UserDefaults.standard.set(engine, forKey: "timerEngineV062") }
    }
    private static func savedEngineV062() -> String {
        let saved = UserDefaults.standard.string(forKey: "timerEngineV062") ?? "Hybrid"
        return ["Hybrid", "Standard", "Clean", "Advanced"].contains(saved) ? saved : "Hybrid"
    }
    var canRestoreDefaults: Bool { !floatingActive && !opening && !advancedPreparing }''')
change('    private var configuredEngine = "Standard"', '    private var configuredEngine = TimerModel.savedEngineV062()')
change('Restart the app to return to Standard.', 'Hybrid is the default; your selected engine is remembered.')
change('Text("Hybrid — Talk Lock trial").tag("Hybrid")', 'Text("Hybrid (default)").tag("Hybrid")')

# One color source for all timer renderers. Migrate the old persistent shade and black toggle.
change('    @Published var backgroundShade = UserDefaults.standard.object(forKey: "backgroundShade") as? Double ?? 0.0 { didSet { saveAppearance() } }', '''    @Published var backgroundHex = TimerModel.savedBackgroundV062() { didSet { saveAppearance() } }
    @Published var backgroundOpacity = 1.0 { didSet { renderFrame(); callFace?.setNeedsDisplay(); advancedSourceFace?.setNeedsDisplay() } }
    private static func savedBackgroundV062() -> String {
        let d = UserDefaults.standard
        if let hex = d.string(forKey: "backgroundHexV062"), hex.count == 6, UInt32(hex, radix: 16) != nil { return hex }
        if d.bool(forKey: "blackBackground") { return "000000" }
        let shade = min(1.0, max(0.0, d.double(forKey: "backgroundShade")))
        func byte(_ component: Double) -> Int { Int((component * 255).rounded()) }
        return String(format: "%02X%02X%02X", byte(0.06 + shade * 0.18), byte(0.09 + shade * 0.18), byte(0.14 + shade * 0.18))
    }''')
change('    @Published var blackBackground = UserDefaults.standard.bool(forKey: "blackBackground") { didSet { saveAppearance() } }\n', '')
change('''    var backgroundColor: UIColor {
        if blackBackground { return .black }
        let shade = CGFloat(min(1, max(0, backgroundShade)))
        return UIColor(red: 0.06 + shade * 0.18, green: 0.09 + shade * 0.18, blue: 0.14 + shade * 0.18, alpha: 1)
    }''', '''    var backgroundColor: UIColor { TimerPalette.color(backgroundHex) }
    var backgroundLabelColor: UIColor {
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        backgroundColor.getRed(&r, green: &g, blue: &b, alpha: &a)
        return (0.299*r + 0.587*g + 0.114*b) > 0.6 ? .darkGray : .lightGray
    }''')
change('d.set(digitsOnly, forKey: "digitsOnly"); d.set(backgroundShade, forKey: "backgroundShade")', 'd.set(digitsOnly, forKey: "digitsOnly"); d.set(backgroundHex, forKey: "backgroundHexV062")')
change('d.set(ringMode, forKey: "ringMode"); d.set(compactPiP, forKey: "compactPiP"); d.set(blackBackground, forKey: "blackBackground")', 'd.set(ringMode, forKey: "ringMode"); d.set(compactPiP, forKey: "compactPiP")')
change('''        digitsOnly = false; backgroundShade = 0; ringMode = true; compactPiP = false; blackBackground = false''', '''        digitsOnly = false; backgroundHex = "0F1724"; ringMode = true; compactPiP = false
        backgroundOpacity = 1.0
        if canRestoreDefaults && engine != "Hybrid" { selectEngine("Hybrid") }''')
change('    @Published var advancedBackground = "Match timer"\n', '')
change('''    var advancedColor: UIColor {
        switch advancedBackground {
        case "Black": return .black
        case "Gray": return UIColor(white: 0.24, alpha: 1)
        case "Navy": return UIColor(red: 0.06, green: 0.09, blue: 0.14, alpha: 1)
        default: return backgroundColor
        }
    }''', '')
change('    @Published var experimentalOpacity = 1.0\n', '')
change('m.advancedColor.withAlphaComponent(CGFloat(m.experimentalOpacity))', 'm.backgroundColor.withAlphaComponent(CGFloat(m.backgroundOpacity))')
change('''                        Picker("Floating background", selection: $model.advancedBackground) {
                            ForEach(["Match timer", "Black", "Navy", "Gray"], id: \\.self) { Text($0).tag($0) }
                        }
''', '')
change('''                        Text("Requested background opacity: \\(Int(model.experimentalOpacity * 100))%")
                        Slider(value: $model.experimentalOpacity, in: 0...1)
                        Text("V0.4 testing showed no true transparency. This still requests content alpha only. Close and reopen PiP to change preferred size.").font(.caption).foregroundStyle(.secondary)
''', '')
change('Hybrid background is opaque. Compact proportions omit the ring to keep digits readable.', 'Compact proportions omit the ring to keep digits readable.')
change('''                    Toggle("Pure black background", isOn: $model.blackBackground)
                    Text("Background brightness")
                    Slider(value: $model.backgroundShade, in: 0...1) { Text("Background brightness") } minimumValueLabel: { Image(systemName: "moon.fill") } maximumValueLabel: { Image(systemName: "sun.max.fill") }
                    Text("Background brightness only. iPadOS Picture-in-Picture does not provide a supported window opacity control.").font(.caption).foregroundStyle(.secondary)
''', '')
change('''                Section("Normal timer color") {''', r'''                Section("Background Color") {
                    let presets = [("Pure Black", "000000"), ("Charcoal", "202124"), ("Dark Navy", "0F1724"), ("Dark Gray", "383838"), ("White", "FFFFFF")]
                    LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 5), spacing: 8) {
                        ForEach(presets.indices, id: \.self) { index in
                            let preset = presets[index]
                            Button { model.backgroundHex = preset.1 } label: {
                                VStack(spacing: 5) {
                                    RoundedRectangle(cornerRadius: 8)
                                        .fill(Color(uiColor: TimerPalette.color(preset.1)))
                                        .frame(width: 36, height: 36)
                                        .overlay { RoundedRectangle(cornerRadius: 8).strokeBorder(Color.secondary, lineWidth: 1) }
                                        .overlay {
                                            if model.backgroundHex == preset.1 {
                                                Image(systemName: "checkmark").font(.headline)
                                                    .foregroundStyle(preset.1 == "FFFFFF" ? Color.black : Color.white)
                                            }
                                        }
                                    Text(preset.0).font(.caption2).foregroundStyle(.primary).multilineTextAlignment(.center)
                                }
                            }.buttonStyle(.plain).accessibilityLabel(preset.0)
                        }
                    }.padding(.vertical, 8)
                    HexColorRow(label: "Custom background", hex: $model.backgroundHex)
                    if model.engine == "Hybrid" || model.engine == "Advanced" {
                        Text("Experimental floating background opacity: \(Int(model.backgroundOpacity * 100))%")
                        Slider(value: $model.backgroundOpacity, in: 0...1, step: 0.05)
                        HStack { Text("Transparent"); Spacer(); Text("Solid") }.font(.caption).foregroundStyle(.secondary)
                        ZStack {
                            VStack(spacing: 5) {
                                ForEach(0..<5) { i in
                                    Text("Background text • Preview \(i + 1)").font(.caption).foregroundStyle(.white)
                                }
                            }.frame(maxWidth: .infinity).padding(8)
                            Color(uiColor: model.backgroundColor).opacity(model.backgroundOpacity)
                            Text(model.display).font(.system(size: 38, weight: .bold)).monospacedDigit().foregroundStyle(Color(uiColor: model.tint))
                        }.frame(height: 112).background(Color.blue.opacity(0.55)).clipShape(RoundedRectangle(cornerRadius: 10))
                        Text("Preview simulates alpha. iPadOS may still show an opaque floating window. This affects background pixels only and returns to solid on app restart. Test over JW Library; use 100% if it does not work.").font(.caption).foregroundStyle(.secondary)
                    }
                }
                Section("Normal timer color") {''')
change('Section { Button("Restore appearance defaults", role: .destructive) { model.restoreAppearance() } }', '''Section {
                    Button("Restore appearance defaults", role: .destructive) { model.restoreAppearance() }.disabled(!model.canRestoreDefaults)
                    if !model.canRestoreDefaults { Text("Close the floating timer before restoring defaults.").font(.caption).foregroundStyle(.secondary) }
                }''')
# Actual alpha experiment: preserve premultiplied alpha in the already BGRA-backed CGContext.
# Solid mode remains exactly opaque; other media engines remain opaque.
change('''            context.setFillColor((hybrid ? advancedColor : backgroundColor).cgColor); context.fill(CGRect(x: 0, y: 0, width: width, height: height))''', '''            let frameRect = CGRect(x: 0, y: 0, width: width, height: height)
            let alpha = hybrid ? CGFloat(backgroundOpacity) : 1
            context.setBlendMode(.copy)
            context.setFillColor(backgroundColor.withAlphaComponent(alpha).cgColor)
            context.fill(frameRect)
            context.setBlendMode(.normal)''')
change('''        let hybrid = configuredEngine == "Hybrid"
        let size =''', '''        let hybrid = configuredEngine == "Hybrid"
        let transparent = hybrid && backgroundOpacity < 1
        layer.isOpaque = !transparent
        layer.backgroundColor = transparent ? UIColor.clear.cgColor : backgroundColor.cgColor
        let size =''')
# Reuse contrast-aware labels in the existing displays, without modifying warning/digit colors.
s = s.replace('color: .lightGray)', 'color: backgroundLabelColor)')
# The Advanced UIView has its own draw() implementation with m-qualified accesses.
# Keep the original Advanced label colors unless its draw helper uses a model reference.
advanced_start = s.index('final class ExperimentalTimerFace: UIView')
s = s[:advanced_start] + s[advanced_start:].replace('color: backgroundLabelColor)', 'color: m.backgroundLabelColor)')

# Keep labels readable when using light backgrounds in every renderer.
for label in [
    'Text(model.countdown ? "REMAINING" : "ELAPSED").font(.caption2).foregroundStyle(.secondary)',
    'Text("PAUSED").font(.caption2).foregroundStyle(.secondary)',
    'Text(model.countdown ? "REMAINING" : "ELAPSED").font(.caption).foregroundStyle(.secondary)',
    'Text(model.running ? "RUNNING" : "PAUSED").font(.caption).foregroundStyle(.secondary)',
]:
    change(label, label.replace('.foregroundStyle(.secondary)', '.foregroundStyle(Color(uiColor: model.backgroundLabelColor))'))
s = s.replace('color:.lightGray,weight:.medium', 'color:m.backgroundLabelColor,weight:.medium')
# Invalidate the Advanced face immediately when changing the shared color.
change('    @Published var backgroundHex = TimerModel.savedBackgroundV062() { didSet { saveAppearance() } }',
       '    @Published var backgroundHex = TimerModel.savedBackgroundV062() { didSet { saveAppearance(); callFace?.setNeedsDisplay(); advancedSourceFace?.setNeedsDisplay() } }')

# Durable checkpoint snapshots. Archive an interrupted talk on process relaunch, because
# the timer clock itself starts fresh. No change to live shortcut names or timer mechanics.
change('struct TalkCheckpoint: Identifiable {\n    let id = UUID()', 'struct TalkCheckpoint: Identifiable, Codable {\n    var id = UUID()')
change('    @Published private(set) var previousTalkCheckpoints: [TalkCheckpoint] = []', '''    @Published private(set) var previousTalkCheckpoints: [TalkCheckpoint] = []
    @Published private(set) var savedTalkHistory: [SavedTalkCheckpointSession] = []
    private var checkpointSessionDate: Date?
    private let checkpointStorageKey = "talkCheckpointHistoryV062"

    private func saveCheckpointHistory() {
        let snapshot = TalkCheckpointSnapshot(current: talkCheckpoints, currentDate: checkpointSessionDate, history: savedTalkHistory)
        if let data = try? JSONEncoder().encode(snapshot) {
            UserDefaults.standard.set(data, forKey: checkpointStorageKey)
        }
    }
    private func restoreCheckpointHistory() {
        guard let data = UserDefaults.standard.data(forKey: checkpointStorageKey),
              let snapshot = try? JSONDecoder().decode(TalkCheckpointSnapshot.self, from: data) else { return }
        savedTalkHistory = snapshot.history
        if !snapshot.current.isEmpty {
            savedTalkHistory.insert(SavedTalkCheckpointSession(date: snapshot.currentDate ?? Date(), points: snapshot.current), at: 0)
        }
        previousTalkCheckpoints = savedTalkHistory.first?.points ?? []
        saveCheckpointHistory()
    }
    func clearSavedCheckpointHistory() {
        savedTalkHistory.removeAll()
        previousTalkCheckpoints.removeAll()
        saveCheckpointHistory()
    }''')
change('''        model.talkCheckpoints.append(TalkCheckpoint(elapsed: seconds,
                                                    segment: seconds - previous,
                                                    remaining: remaining))''', '''        if model.checkpointSessionDate == nil { model.checkpointSessionDate = Date() }
        model.talkCheckpoints.append(TalkCheckpoint(elapsed: seconds,
                                                    segment: seconds - previous,
                                                    remaining: remaining))
        model.saveCheckpointHistory()''')
change('''            previousTalkCheckpoints = talkCheckpoints
            talkCheckpoints.removeAll()''', '''            previousTalkCheckpoints = talkCheckpoints
            savedTalkHistory.insert(SavedTalkCheckpointSession(date: checkpointSessionDate ?? Date(), points: talkCheckpoints), at: 0)
            talkCheckpoints.removeAll()
            checkpointSessionDate = nil
            saveCheckpointHistory()''')
change('''        super.init()
        layer.videoGravity''', '''        super.init()
        restoreCheckpointHistory()
        UserDefaults.standard.set(backgroundHex, forKey: "backgroundHexV062")
        layer.videoGravity''')
change('private enum TalkCheckpointError: LocalizedError {', '''struct SavedTalkCheckpointSession: Identifiable, Codable {
    var id = UUID()
    let date: Date
    let points: [TalkCheckpoint]
}
private struct TalkCheckpointSnapshot: Codable {
    let current: [TalkCheckpoint]
    let currentDate: Date?
    let history: [SavedTalkCheckpointSession]
}

private enum TalkCheckpointError: LocalizedError {''')
change('''                    Text("Use the Record Floating Talk Checkpoint shortcut during your talk. Reset starts a new list and retains the previous nonempty list until the app is closed.")''', '''                    ForEach(Array(model.savedTalkHistory.dropFirst())) { session in
                        DisclosureGroup(session.date.formatted(date: .abbreviated, time: .shortened)) {
                            TalkCheckpointReview(title: "Saved talk", points: session.points)
                        }
                    }
                    if !model.savedTalkHistory.isEmpty {
                        Button("Clear saved history", role: .destructive) { confirmingHistoryClear = true }
                    }
                    Text("Checkpoints are saved on this device. Reset or relaunch archives the recorded points; the clock starts fresh on relaunch.")''')
change('''struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel''', '''struct AppearanceSettings: View {
    @State private var confirmingHistoryClear = false
    @ObservedObject var model: TimerModel''')
change('''            }.navigationTitle("Appearance").toolbar''', '''            }.confirmationDialog("Clear saved checkpoint history?", isPresented: $confirmingHistoryClear, titleVisibility: .visible) {
                Button("Clear saved history", role: .destructive) { model.clearSavedCheckpointHistory() }
                Button("Cancel", role: .cancel) { }
            } message: { Text("Current talk checkpoints will remain.") }
            .navigationTitle("Appearance").toolbar''')
change('Text("Silent • V0.6.1")', 'Text("Silent • V0.6.2")')
for a,b in [("MARKETING_VERSION: '0.6.1'", "MARKETING_VERSION: '0.6.2'"), ("CURRENT_PROJECT_VERSION: '15'", "CURRENT_PROJECT_VERSION: '16'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a,b,1)
for obsolete in ('$model.backgroundShade', '$model.blackBackground', '$model.advancedBackground', '$model.experimentalOpacity', 'advancedColor'):
    if obsolete in s:
        raise SystemExit('Unexpected obsolete reference: ' + obsolete)
p.write_text(s)
project.write_text(t)
print('Applied V0.6.2: unified appearance, Hybrid default, durable checkpoints, alpha experiment')
