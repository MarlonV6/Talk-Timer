from pathlib import Path

p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()

def change(a, b, count=1):
    global s
    if s.count(a) != count:
        raise SystemExit(f'Unexpected V0.6.2 baseline ({s.count(a)} != {count}): {a[:130]}')
    s = s.replace(a, b, count)

# Remove the failed alpha experiment; preserve the shared color preference.
change('    @Published var backgroundOpacity = 1.0 { didSet { renderFrame(); callFace?.setNeedsDisplay(); advancedSourceFace?.setNeedsDisplay() } }\n', '')
change('        backgroundOpacity = 1.0\n', '')
change('m.backgroundColor.withAlphaComponent(CGFloat(m.backgroundOpacity))', 'm.backgroundColor')
change('''        let transparent = hybrid && backgroundOpacity < 1
        layer.isOpaque = !transparent
        layer.backgroundColor = transparent ? UIColor.clear.cgColor : backgroundColor.cgColor''', '''        layer.isOpaque = true
        layer.backgroundColor = backgroundColor.cgColor''')
change('''            let frameRect = CGRect(x: 0, y: 0, width: width, height: height)
            let alpha = hybrid ? CGFloat(backgroundOpacity) : 1
            context.setBlendMode(.copy)
            context.setFillColor(backgroundColor.withAlphaComponent(alpha).cgColor)
            context.fill(frameRect)
            context.setBlendMode(.normal)''', '''            context.setFillColor(backgroundColor.cgColor)
            context.fill(CGRect(x: 0, y: 0, width: width, height: height))''')
# Remove only the experimental block, leaving presets and custom HEX intact.
a = s.index('                    if model.engine == "Hybrid" || model.engine == "Advanced" {\n                        Text("Experimental floating background opacity:')
b = s.index('                }\n                Section("Normal timer color")', a)
s = s[:a] + s[b:]

# Laps share the existing monotonic clock.  The ledger owns the last split
# independently of displayed/deleted records, so deletion cannot change timing.
change('    @Published var countdown = true { didSet { reset() } }', r'''    @Published var countdown = true { didSet { reset() } }
    @Published private(set) var lapMode = false
    @Published private(set) var lapLedger = LapLedgerV063()
    private var previousUnlimited = false
    private var lastSampleV063: TimeInterval = 0
    @Published private(set) var lapElapsedSecondsV063 = 0
    private let lapStorageKey = "talkTimerLapLedgerV063"
    var timerModeV063: String { lapMode ? "laps" : (countdown ? "countdown" : "up") }
    var canChangeModeV063: Bool { !running && !floatingActive && !opening }
    var lapDisplayV063: String { TalkCheckpoint.time(lapElapsedSecondsV063) }
    var totalDisplayV063: String { TalkCheckpoint.time(max(0, elapsed)) }
    var lapNumberV063: Int { lapLedger.nextNumber }
    var canRecordLapV063: Bool { lapMode && running && lapElapsedSecondsV063 > 0 }

    func selectTimerModeV063(_ value: String) {
        guard canChangeModeV063, value != timerModeV063,
              ["countdown", "up", "laps"].contains(value) else { return }
        reset()
        if value == "laps" {
            previousUnlimited = unlimited
            if countdown { countdown = false }
            if !unlimited { unlimited = true }
            lapMode = true
        } else {
            if lapMode {
                lapMode = false
                if unlimited != previousUnlimited { unlimited = previousUnlimited }
            }
            let wantsCountdown = value == "countdown"
            if countdown != wantsCountdown { countdown = wantsCountdown }
        }
        tick()
    }

    private func saveLapsV063() {
        if let data = try? JSONEncoder().encode(lapLedger) {
            UserDefaults.standard.set(data, forKey: lapStorageKey)
        }
    }
    private func restoreLapsV063() {
        if let data = UserDefaults.standard.data(forKey: lapStorageKey),
           var saved = try? JSONDecoder().decode(LapLedgerV063.self, from: data) {
            saved.archiveAndReset()
            lapLedger = saved
            saveLapsV063()
        }
    }
    func recordLapV063() throws {
        guard lapMode && running else { throw LapErrorV063.notRunning }
        tick()
        var ledger = lapLedger
        guard ledger.record(at: lastSampleV063) else { throw LapErrorV063.duplicate }
        lapLedger = ledger
        lapElapsedSecondsV063 = 0
        saveLapsV063()
        renderFrame(); callFace?.setNeedsDisplay(); advancedSourceFace?.setNeedsDisplay()
        logPiP("Lap \(ledger.nextNumber - 1) recorded; total clock unchanged")
    }
    @MainActor static func recordLiveLapV063() throws {
        guard let model = shortcutModel, model.configuredEngine == "Hybrid",
              model.floatingActive, model.pip?.isPictureInPictureActive == true else {
            throw ResearchResetError.noLiveHybrid
        }
        try model.recordLapV063()
    }
    private func archiveLapsV063() {
        var ledger = lapLedger
        ledger.archiveAndReset()
        lapLedger = ledger
        saveLapsV063()
    }
    func deleteLapV063(_ id: UUID) {
        var ledger = lapLedger; ledger.delete(id); lapLedger = ledger; saveLapsV063()
    }
    func renameLapV063(_ id: UUID, _ name: String) {
        var ledger = lapLedger; ledger.rename(id, name); lapLedger = ledger; saveLapsV063()
    }
    func clearCurrentLapsV063() {
        var ledger = lapLedger; ledger.current.removeAll(); lapLedger = ledger; saveLapsV063()
    }
    func clearAllLapsV063() {
        var ledger = lapLedger; ledger.current.removeAll(); ledger.history.removeAll(); lapLedger = ledger; saveLapsV063()
    }
    func deleteLapSessionV063(_ id: UUID) {
        var ledger = lapLedger; ledger.history.removeAll { $0.id == id }; lapLedger = ledger; saveLapsV063()
    }''')
change('        restoreCheckpointHistory()\n', '        restoreCheckpointHistory()\n        restoreLapsV063()\n')
change('    func reset() { archiveTalkCheckpoints();', '    func reset() { archiveTalkCheckpoints(); archiveLapsV063();')
change('''        let n = Int(accumulated + (start.map { ProcessInfo.processInfo.systemUptime - $0 } ?? 0))
        if n != elapsed { elapsed = n }''', '''        lastSampleV063 = accumulated + (start.map { ProcessInfo.processInfo.systemUptime - $0 } ?? 0)
        let n = Int(lastSampleV063)
        if n != elapsed { elapsed = n }
        let lapSeconds = lapMode ? max(0, Int(lastSampleV063 - lapLedger.anchor)) : 0
        if lapSeconds != lapElapsedSecondsV063 { lapElapsedSecondsV063 = lapSeconds }''')
# Prevent accidental mixing of checkpoints and participant laps.
change('        // Sample the same clock used by the displayed timer, without toggling it.', '''        guard !model.lapMode else { throw LapErrorV063.useLap }
        // Sample the same clock used by the displayed timer, without toggling it.''')
# Dedicated record deletion methods. Removing records leaves timing untouched.
change('    private var checkpointSessionDate: Date?', '    private var checkpointSessionDate: Date?\n    private var checkpointAnchorV063 = 0')
change('let previous = model.talkCheckpoints.last?.elapsed ?? 0', 'let previous = model.checkpointAnchorV063')
change('        model.saveCheckpointHistory()\n    }\n\n    private func archiveTalkCheckpoints() {', '        model.checkpointAnchorV063 = seconds\n        model.saveCheckpointHistory()\n    }\n\n    private func archiveTalkCheckpoints() {\n        checkpointAnchorV063 = 0')
change('    let points: [TalkCheckpoint]\n}', '    var points: [TalkCheckpoint]\n}')
change('    func clearSavedCheckpointHistory() {', '''    func clearCurrentCheckpointsV063() {
        talkCheckpoints.removeAll(); checkpointSessionDate = nil; saveCheckpointHistory()
    }
    func deleteCheckpointPointV063(_ id: UUID) {
        talkCheckpoints.removeAll { $0.id == id }
        for i in savedTalkHistory.indices { savedTalkHistory[i].points.removeAll { $0.id == id } }
        savedTalkHistory.removeAll { $0.points.isEmpty }
        previousTalkCheckpoints = savedTalkHistory.first?.points ?? []
        saveCheckpointHistory()
    }
    func deleteCheckpointSessionV063(_ id: UUID) {
        savedTalkHistory.removeAll { $0.id == id }
        previousTalkCheckpoints = savedTalkHistory.first?.points ?? []
        saveCheckpointHistory()
    }
    func clearAllCheckpointsV063() {
        clearCurrentCheckpointsV063(); clearSavedCheckpointHistory()
    }
    func clearSavedCheckpointHistory() {''')
# Ignore incidental media commands when minimal controls are selected.  With
# full controls enabled, ignore callbacks during the close lifecycle only.
change('    private var opening = false', '    private var opening = false\n    private var closingPiPV063 = false')
change('        logPiP("Will start")', '        closingPiPV063 = false\n        logPiP("Will start")')
change('        logPiP("Will stop")', '        closingPiPV063 = true\n        logPiP("Will stop")')
change('            let changed = self.running != playing', '''            if self.configuredEngine == "Hybrid" &&
                (!self.hybridPlaybackControls || self.closingPiPV063 || !self.floatingActive) {
                self.logPiP("Hybrid incidental playback command ignored; clock unchanged")
                return
            }
            let changed = self.running != playing''')
# All sample-buffer engines use the same split display. Scale to actual frame.
change('            if hybrid {\n                let w = CGFloat(width), h = CGFloat(height), side = min(w,h)', r'''            if lapMode {
                let w = CGFloat(width), h = CGFloat(height), side = min(w,h)
                func line(_ value: String, center: CGFloat, size: CGFloat, color: UIColor, weight: UIFont.Weight) {
                    let base = UIFont.monospacedDigitSystemFont(ofSize: size, weight: weight)
                    let measured = (value as NSString).size(withAttributes: [.font: base])
                    let font = UIFont.monospacedDigitSystemFont(ofSize: size * min(1, w * 0.92 / max(1, measured.width)), weight: weight)
                    let height = (value as NSString).size(withAttributes: [.font: font]).height
                    draw(value, y: h * center - height / 2, font: font, color: color)
                }
                line("TOTAL ELAPSED", center: 0.09, size: side * 0.075, color: backgroundLabelColor, weight: .medium)
                line(totalDisplayV063, center: 0.28, size: side * 0.24, color: tint, weight: .bold)
                line("LAP \(lapNumberV063)", center: 0.49, size: side * 0.085, color: backgroundLabelColor, weight: .medium)
                line(lapDisplayV063, center: 0.72, size: side * 0.32, color: tint, weight: .bold)
                if !running { line("PAUSED", center: 0.94, size: side * 0.065, color: backgroundLabelColor, weight: .medium) }
                else if let last = lapLedger.current.last { line("LAST: \(TalkCheckpoint.time(last.duration))", center: 0.94, size: side * 0.065, color: backgroundLabelColor, weight: .medium) }
            } else if hybrid {
                let w = CGFloat(width), h = CGFloat(height), side = min(w,h)''')
# Advanced UIView uses the same timing data, with its own drawing helper.
change('        let ring = m.experimentalRing && !m.digitsOnly && (m.countdown || !m.unlimited) && h >= w * 0.55', '        let ring = !m.lapMode && m.experimentalRing && !m.digitsOnly && (m.countdown || !m.unlimited) && h >= w * 0.55')
change('        let label = !m.digitsOnly && h > 80', r'''        if m.lapMode {
            text("TOTAL ELAPSED", size: side * 0.075, y: h * 0.09, color: m.backgroundLabelColor, weight: .medium, maxWidth: w * 0.92)
            text(m.totalDisplayV063, size: side * 0.24, y: h * 0.28, color: m.tint, weight: .bold, maxWidth: w * 0.92)
            text("LAP \(m.lapNumberV063)", size: side * 0.085, y: h * 0.49, color: m.backgroundLabelColor, weight: .medium, maxWidth: w * 0.92)
            text(m.lapDisplayV063, size: side * 0.32, y: h * 0.72, color: m.tint, weight: .bold, maxWidth: w * 0.92)
            if !m.running { text("PAUSED", size: side * 0.065, y: h * 0.94, color: m.backgroundLabelColor, weight: .medium, maxWidth: w * 0.92) }
            else if let last = m.lapLedger.current.last { text("LAST: \(TalkCheckpoint.time(last.duration))", size: side * 0.065, y: h * 0.94, color: m.backgroundLabelColor, weight: .medium, maxWidth: w * 0.92) }
            return
        }
        let label = !m.digitsOnly && h > 80''')
# Preserve original main and compact layout; add third mode and contextual Lap button.
change('Picker("Mode", selection: $model.countdown) { Text("Countdown").tag(true); Text("Count up").tag(false) }.pickerStyle(.segmented).disabled(model.running)', 'Picker("Mode", selection: Binding(get: { model.timerModeV063 }, set: { model.selectTimerModeV063($0) })) { Text("Countdown").tag("countdown"); Text("Count up").tag("up"); Text("Laps").tag("laps") }.pickerStyle(.segmented).disabled(!model.canChangeModeV063)', 2)
change('    @State private var showingSettings = false', '    @State private var showingSettings = false\n    @State private var showingRecordsV063 = false')
change('        .sheet(isPresented: $showingSettings) { AppearanceSettings(model: model).preferredColorScheme(.dark) }', '''        .sheet(isPresented: $showingSettings) { AppearanceSettings(model: model).preferredColorScheme(.dark) }
        .sheet(isPresented: $showingRecordsV063) { TimingRecordsV063(model: model).preferredColorScheme(.dark) }''')
change('                    Text(model.status).font(.footnote).foregroundStyle(.secondary)', '''                    Button { showingRecordsV063 = true } label: { Label("Timing records", systemImage: "list.bullet.rectangle") }.buttonStyle(.bordered)
                    Text(model.status).font(.footnote).foregroundStyle(.secondary)''')
change('            DisclosureGroup("Timer setup") {', '''            if model.lapMode { Button { try? model.recordLapV063() } label: { Label("Lap", systemImage: "flag.fill") }.buttonStyle(.borderedProminent).disabled(!model.canRecordLapV063) }
            Button("Timing records") { showingRecordsV063 = true }.buttonStyle(.bordered)
            DisclosureGroup("Timer setup") {''')
change('if !model.countdown { Toggle("Unlimited stopwatch", isOn: $model.unlimited).disabled(model.running) }', 'if !model.countdown && !model.lapMode { Toggle("Unlimited stopwatch", isOn: $model.unlimited).disabled(model.running) }')
change('Label(model.running ? "Pause" : "Start", systemImage:', 'Label(model.running ? "Pause" : (model.elapsed > 0 ? "Resume" : "Start"), systemImage:')
# Main preview retains the sample layer even if SwiftUI draws the face above it.
change('if model.ringMode || model.floatingActive { timerFace }', 'if model.lapMode || model.ringMode || model.floatingActive { timerFace }')
change('                VStack(spacing: 4) {\n                    if !model.digitsOnly { Text(model.countdown ? "REMAINING" : "ELAPSED")', '''                if model.lapMode {
                    LapFaceV063(model: model, side: side)
                } else {
                VStack(spacing: 4) {
                    if !model.digitsOnly { Text(model.countdown ? "REMAINING" : "ELAPSED")''')
change('                }.frame(width: side * 0.83)', '                }.frame(width: side * 0.83)\n                }')
change('            HStack(spacing: 24) {', '''            if model.lapMode {
                Button { try? model.recordLapV063() } label: { Label("Lap", systemImage: "flag.fill") }
                    .buttonStyle(.borderedProminent).disabled(!model.canRecordLapV063)
                Text("Record a lap to save the participant’s time and start the next from zero.").font(.caption).foregroundStyle(.secondary)
            }
            HStack(spacing: 24) {''')
# Compact mode already has a quick Lap button above its collapsed setup.
change('                            controls.frame(maxWidth: 380)', '                            timerControlsV063(showLap: true).frame(maxWidth: 380)')
change('                        controls\n', '                        timerControlsV063(showLap: true)\n')
change('                controls\n', '                timerControlsV063(showLap: false)\n')
change('    private var controls: some View {', '    private func timerControlsV063(showLap: Bool) -> some View {')
change('''            if model.lapMode {
                Button { try? model.recordLapV063() }''', '''            if model.lapMode && showLap {
                Button { try? model.recordLapV063() }''')

# Move checkpoint records out of Appearance into a dedicated modal.
a = s.index('                Section("Talk checkpoints") {')
b = s.index('                Section("PiP diagnostics") {', a)
s = s[:a] + s[b:]
change('    @State private var confirmingHistoryClear = false\n', '')
change('''            }.confirmationDialog("Clear saved checkpoint history?", isPresented: $confirmingHistoryClear, titleVisibility: .visible) {
                Button("Clear saved history", role: .destructive) { model.clearSavedCheckpointHistory() }
                Button("Cancel", role: .cancel) { }
            } message: { Text("Current talk checkpoints will remain.") }
            .navigationTitle("Appearance").toolbar''', '''            }.navigationTitle("Appearance").toolbar''')
# Existing intent identifiers remain exactly the same; add one independent action.
change('struct TalkTimerResearchShortcuts: AppShortcutsProvider {', '''struct RecordLiveTalkLapIntent: AppIntent {
    static var title: LocalizedStringResource = "Record Floating Talk Lap"
    static var description = IntentDescription("Save the current lap and start the next lap without stopping total elapsed time.")
    static var openAppWhenRun: Bool = false
    @MainActor func perform() async throws -> some IntentResult {
        try TimerModel.recordLiveLapV063()
        return .result()
    }
}

struct TalkTimerResearchShortcuts: AppShortcutsProvider {''')
change('shortTitle: "Checkpoint", systemImageName: "flag.fill")', r'''shortTitle: "Checkpoint", systemImageName: "flag.fill")
        AppShortcut(intent: RecordLiveTalkLapIntent(),
                    phrases: ["Record lap in \(.applicationName)"],
                    shortTitle: "Lap", systemImageName: "stopwatch.fill")''')

# Lap domain logic is intentionally Foundation-only to allow standalone tests.
LAP_CORE = r'''
struct LapRecordV063: Identifiable, Codable {
    var id = UUID()
    let number: Int
    let duration: Int
    let total: Int
    var name = ""
}
struct LapSessionV063: Identifiable, Codable {
    var id = UUID()
    let date: Date
    var records: [LapRecordV063]
}
struct LapLedgerV063: Codable {
    var current: [LapRecordV063] = []
    var history: [LapSessionV063] = []
    var anchor: TimeInterval = 0
    var nextNumber = 1
    var date: Date? = nil
    mutating func record(at elapsed: TimeInterval) -> Bool {
        guard elapsed - anchor >= 1 else { return false }
        if date == nil { date = Date() }
        current.append(LapRecordV063(number: nextNumber, duration: Int(elapsed - anchor), total: Int(elapsed)))
        anchor = elapsed
        nextNumber += 1
        return true
    }
    mutating func archiveAndReset() {
        if !current.isEmpty { history.insert(LapSessionV063(date: date ?? Date(), records: current), at: 0) }
        current.removeAll(); anchor = 0; nextNumber = 1; date = nil
    }
    mutating func delete(_ id: UUID) {
        current.removeAll { $0.id == id }
        for i in history.indices { history[i].records.removeAll { $0.id == id } }
        history.removeAll { $0.records.isEmpty }
    }
    mutating func rename(_ id: UUID, _ name: String) {
        if let i = current.firstIndex(where: { $0.id == id }) { current[i].name = name; return }
        for i in history.indices {
            if let j = history[i].records.firstIndex(where: { $0.id == id }) { history[i].records[j].name = name; return }
        }
    }
    func name(for id: UUID) -> String {
        if let record = current.first(where: { $0.id == id }) { return record.name }
        return history.lazy.flatMap { $0.records }.first(where: { $0.id == id })?.name ?? ""
    }
}
private enum LapErrorV063: LocalizedError {
    case notRunning, duplicate, useLap
    var errorDescription: String? {
        switch self {
        case .notRunning: return "Select Laps mode and start the stopwatch first."
        case .duplicate: return "No additional whole second has elapsed since the last lap."
        case .useLap: return "Use the Record Floating Talk Lap action in Laps mode."
        }
    }
}
'''
LAP_UI = r'''
private struct LapFaceV063: View {
    @ObservedObject var model: TimerModel
    let side: CGFloat
    var body: some View {
        VStack(spacing: max(2, side * 0.012)) {
            Text("TOTAL ELAPSED").font(.system(size: side * 0.065, weight: .medium)).foregroundStyle(Color(uiColor: model.backgroundLabelColor))
            Text(model.totalDisplayV063).font(.system(size: side * 0.23, weight: .bold)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.4).foregroundStyle(Color(uiColor: model.tint))
            Divider()
            Text("LAP \(model.lapNumberV063)").font(.system(size: side * 0.07, weight: .medium)).foregroundStyle(Color(uiColor: model.backgroundLabelColor))
            Text(model.lapDisplayV063).font(.system(size: side * 0.31, weight: .bold)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.4).foregroundStyle(Color(uiColor: model.tint))
            Text(!model.running ? "PAUSED" : model.lapLedger.current.last.map { "LAST: \(TalkCheckpoint.time($0.duration))" } ?? " ")
                .font(.system(size: side * 0.06, weight: .medium)).foregroundStyle(Color(uiColor: model.backgroundLabelColor))
        }.frame(width: side * 0.92, height: side * 0.96)
    }
}
private enum RecordDeleteV063: Identifiable {
    case currentCheckpoints, checkpointPoint(UUID), checkpointSession(UUID), savedCheckpoints, allCheckpoints
    case lap(UUID), lapSession(UUID), currentLaps, allLaps
    var id: String {
        switch self {
        case .currentCheckpoints: return "currentCheckpoints"
        case .checkpointPoint(let id): return "point-\(id)"
        case .checkpointSession(let id): return "checkpoint-\(id)"
        case .savedCheckpoints: return "savedCheckpoints"
        case .allCheckpoints: return "allCheckpoints"
        case .lap(let id): return "lap-\(id)"
        case .lapSession(let id): return "lapSession-\(id)"
        case .currentLaps: return "currentLaps"
        case .allLaps: return "allLaps"
        }
    }
    var title: String {
        switch self {
        case .currentCheckpoints: return "Clear current checkpoints?"
        case .checkpointPoint: return "Delete this checkpoint?"
        case .checkpointSession: return "Delete this saved talk?"
        case .savedCheckpoints: return "Clear saved checkpoint history?"
        case .allCheckpoints: return "Clear all checkpoint records?"
        case .lap: return "Delete this lap?"
        case .lapSession: return "Delete this saved lap session?"
        case .currentLaps: return "Clear current laps?"
        case .allLaps: return "Clear all lap records?"
        }
    }
}
private struct TimingRecordsV063: View {
    @ObservedObject var model: TimerModel
    @Environment(\.dismiss) private var dismiss
    @State private var tab = "checkpoints"
    @State private var pending: RecordDeleteV063?
    var body: some View {
        NavigationStack {
            Form {
                Picker("Records", selection: $tab) {
                    Text("Checkpoints").tag("checkpoints")
                    Text("Laps").tag("laps")
                }.pickerStyle(.segmented)
                if tab == "checkpoints" {
                    Section("Current talk") {
                        checkpointRows(model.talkCheckpoints)
                        if !model.talkCheckpoints.isEmpty { Button("Clear current checkpoints", role: .destructive) { pending = .currentCheckpoints } }
                    }
                    Section("Saved talks") {
                        if model.savedTalkHistory.isEmpty { Text("No saved talks").foregroundStyle(.secondary) }
                        ForEach(model.savedTalkHistory) { session in
                            DisclosureGroup(session.date.formatted(date: .abbreviated, time: .shortened)) {
                                checkpointRows(session.points)
                                Button("Delete this talk", role: .destructive) { pending = .checkpointSession(session.id) }
                            }
                        }
                        if !model.savedTalkHistory.isEmpty { Button("Clear saved history", role: .destructive) { pending = .savedCheckpoints } }
                        if !model.savedTalkHistory.isEmpty || !model.talkCheckpoints.isEmpty { Button("Clear all checkpoint records", role: .destructive) { pending = .allCheckpoints } }
                    }
                } else {
                    Section("Current laps") {
                        if model.lapLedger.current.isEmpty { Text("No laps recorded").foregroundStyle(.secondary) }
                        ForEach(model.lapLedger.current) { record in lapRow(record) }
                        if !model.lapLedger.current.isEmpty { Button("Clear current laps", role: .destructive) { pending = .currentLaps } }
                    }
                    Section("Saved lap sessions") {
                        if model.lapLedger.history.isEmpty { Text("No saved lap sessions").foregroundStyle(.secondary) }
                        ForEach(model.lapLedger.history) { session in
                            DisclosureGroup(session.date.formatted(date: .abbreviated, time: .shortened)) {
                                ForEach(session.records) { record in lapRow(record) }
                                Button("Delete this session", role: .destructive) { pending = .lapSession(session.id) }
                            }
                        }
                        if !model.lapLedger.current.isEmpty || !model.lapLedger.history.isEmpty { Button("Clear all lap records", role: .destructive) { pending = .allLaps } }
                    }
                }
                Section { Text("Records are saved locally. Deleting records does not stop or reset the clock. Reset or relaunch archives completed records.").font(.caption).foregroundStyle(.secondary) }
            }
            .navigationTitle("Timing records")
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .onAppear { tab = model.lapMode ? "laps" : "checkpoints" }
            .alert(item: $pending) { action in
                Alert(title: Text(action.title), message: Text("This cannot be undone. The timer will not be changed."), primaryButton: .destructive(Text("Delete")) { apply(action) }, secondaryButton: .cancel())
            }
        }
    }
    @ViewBuilder private func checkpointRows(_ points: [TalkCheckpoint]) -> some View {
        if points.isEmpty { Text("No checkpoints yet").foregroundStyle(.secondary) }
        ForEach(Array(points.enumerated()), id: \.element.id) { index, point in
            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Text("Checkpoint \(index + 1)").font(.headline)
                    Spacer()
                    Button(role: .destructive) { pending = .checkpointPoint(point.id) } label: { Image(systemName: "trash") }.buttonStyle(.borderless).accessibilityLabel("Delete checkpoint \(index + 1)")
                }
                Text("Elapsed \(TalkCheckpoint.time(point.elapsed))  •  Section \(TalkCheckpoint.time(point.segment))").monospacedDigit().font(.subheadline)
                if let remaining = point.remaining {
                    Text(remaining < 0 ? "Overtime \(TalkCheckpoint.time(-remaining))" : "Remaining \(TalkCheckpoint.time(remaining))").monospacedDigit().font(.caption).foregroundStyle(.secondary)
                }
            }.padding(.vertical, 4)
        }
    }
    private func lapRow(_ record: LapRecordV063) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text("Lap \(record.number)").font(.headline)
                Spacer()
                Text(TalkCheckpoint.time(record.duration)).font(.title2.bold()).monospacedDigit()
                Button(role: .destructive) { pending = .lap(record.id) } label: { Image(systemName: "trash") }.buttonStyle(.borderless).accessibilityLabel("Delete lap \(record.number)")
            }
            Text("Total elapsed: \(TalkCheckpoint.time(record.total))").font(.caption).foregroundStyle(.secondary).monospacedDigit()
            TextField("Participant name (optional)", text: Binding(get: { model.lapLedger.name(for: record.id) }, set: { model.renameLapV063(record.id, $0) }))
                .font(.subheadline)
        }.padding(.vertical, 4)
    }
    private func apply(_ action: RecordDeleteV063) {
        switch action {
        case .currentCheckpoints: model.clearCurrentCheckpointsV063()
        case .checkpointPoint(let id): model.deleteCheckpointPointV063(id)
        case .checkpointSession(let id): model.deleteCheckpointSessionV063(id)
        case .savedCheckpoints: model.clearSavedCheckpointHistory()
        case .allCheckpoints: model.clearAllCheckpointsV063()
        case .lap(let id): model.deleteLapV063(id)
        case .lapSession(let id): model.deleteLapSessionV063(id)
        case .currentLaps: model.clearCurrentLapsV063()
        case .allLaps: model.clearAllLapsV063()
        }
    }
}
'''
s += '\n' + LAP_CORE + '\n' + LAP_UI
change('Text("Silent • V0.6.2")', 'Text("Silent • V0.6.3")')
for a, b in [("MARKETING_VERSION: '0.6.2'", "MARKETING_VERSION: '0.6.3'"), ("CURRENT_PROJECT_VERSION: '16'", "CURRENT_PROJECT_VERSION: '17'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)
if 'backgroundOpacity' in s or 'confirmingHistoryClear' in s:
    raise SystemExit('Obsolete appearance control remains')
p.write_text(s)
project.write_text(t)
print('Applied V0.6.3: stopwatch laps, timing records, solid backgrounds, Hybrid close guard')
