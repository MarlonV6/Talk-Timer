from pathlib import Path

p = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = p.read_text()
t = project.read_text()

def change(a, b, count=1):
    global s
    if s.count(a) != count:
        raise SystemExit(f'Unexpected V0.6.4 baseline ({s.count(a)} != {count}): {a[:150]}')
    s = s.replace(a, b, count)

# Keep the proven clock and shortcut routing unchanged. Show a static,
# silent reminder only before starting; preserve true paused state.
change('    private var changingModeV064 = false', '''    private var changingModeV064 = false
    @Published var readyReminderV065 = TimerPreferencesV064.bool("readyReminder", true) {
        didSet {
            TimerPreferencesV064.put(readyReminderV065, "readyReminder")
            renderFrame(); callFace?.setNeedsDisplay(); advancedSourceFace?.setNeedsDisplay()
        }
    }
    var stoppedLabelV065: String {
        if readyReminderV065 && elapsed == 0 && accumulated == 0 && start == nil { return "READY TO START" }
        return "PAUSED"
    }
    var stoppedLabelColorV065: UIColor {
        stoppedLabelV065 == "READY TO START" ? tint : backgroundLabelColor
    }''')
change('draw("PAUSED", y: h*0.76, font: labelFont, color: backgroundLabelColor)', 'draw(stoppedLabelV065, y: h*0.76, font: labelFont, color: stoppedLabelColorV065)')
change('text("PAUSED",size:side*0.075,y:h*0.82,color:m.backgroundLabelColor,weight:.medium,maxWidth:w*0.85)', 'text(m.stoppedLabelV065,size:side*0.075,y:h*0.82,color:m.stoppedLabelColorV065,weight:.medium,maxWidth:w*0.85)')
change('Text("PAUSED").font(.caption2).foregroundStyle(Color(uiColor: model.backgroundLabelColor))', 'Text(model.stoppedLabelV065).font(.caption2.weight(.medium)).foregroundStyle(Color(uiColor: model.stoppedLabelColorV065)).lineLimit(1).minimumScaleFactor(0.6)')
change('Text(model.running ? "RUNNING" : "PAUSED").font(.caption).foregroundStyle(Color(uiColor: model.backgroundLabelColor))', 'Text(model.running ? "RUNNING" : model.stoppedLabelV065).font(.caption).foregroundStyle(Color(uiColor: model.running ? model.backgroundLabelColor : model.stoppedLabelColorV065))')
change('if !running { line("PAUSED", center: 0.94, size: side * 0.065, color: backgroundLabelColor, weight: .medium) }', 'if !running { line(stoppedLabelV065, center: 0.94, size: side * 0.065, color: stoppedLabelColorV065, weight: .medium) }')
change('if !m.running { text("PAUSED", size: side * 0.065, y: h * 0.94, color: m.backgroundLabelColor, weight: .medium, maxWidth: w * 0.92) }', 'if !m.running { text(m.stoppedLabelV065, size: side * 0.065, y: h * 0.94, color: m.stoppedLabelColorV065, weight: .medium, maxWidth: w * 0.92) }')
change('Text(!model.running ? "PAUSED" : model.lapLedger.current.last.map', 'Text(!model.running ? model.stoppedLabelV065 : model.lapLedger.current.last.map')
change('                Section("Display") {', '''                Section("Display") {
                    Toggle("Ready to start reminder", isOn: $model.readyReminderV065)''')
change('        experimentalRing = true\n        cleanStyle = 1', '        readyReminderV065 = true\n        experimentalRing = true\n        cleanStyle = 1')

# Optional reusable section plan. Capture a value snapshot in each checkpoint
# so subsequent edits cannot rewrite prior records. Optional Codable fields
# allow old V0.6.2–V0.6.4 history to decode with the same storage key.
change('    private var checkpointAnchorV063 = 0', '''    private var checkpointAnchorV063 = 0
    private var checkpointOrdinalV065 = 0
    @Published var checkpointPlanV065 = CheckpointPlanV065.load() {
        didSet { CheckpointPlanV065.save(checkpointPlanV065) }
    }
    var canEditCheckpointPlanV065: Bool {
        !running && elapsed == 0 && accumulated == 0 && checkpointOrdinalV065 == 0
    }''')
change('''        model.talkCheckpoints.append(TalkCheckpoint(elapsed: seconds,
                                                    segment: seconds - previous,
                                                    remaining: remaining))''', '''        let plan = model.checkpointPlanV065.indices.contains(model.checkpointOrdinalV065)
            ? model.checkpointPlanV065[model.checkpointOrdinalV065] : nil
        model.talkCheckpoints.append(TalkCheckpoint(elapsed: seconds,
                                                    segment: seconds - previous,
                                                    remaining: remaining,
                                                    sectionNameV065: plan?.label,
                                                    plannedSecondsV065: plan?.allocatedSeconds,
                                                    ordinalV065: model.checkpointOrdinalV065 + 1))
        model.checkpointOrdinalV065 += 1''')
change('        checkpointAnchorV063 = 0\n', '        checkpointAnchorV063 = 0\n        checkpointOrdinalV065 = 0\n')
change('''    let remaining: Int?
    static func time''', '''    let remaining: Int?
    var sectionNameV065: String? = nil
    var plannedSecondsV065: Int? = nil
    var ordinalV065: Int? = nil
    static func time''')
change('''                if tab == "checkpoints" {
                    Section("Current talk") {''', '''                if tab == "checkpoints" {
                    Section("Talk plan (optional)") {
                        NavigationLink("Edit section names and times") { CheckpointPlanEditorV065(model: model) }
                        if !model.checkpointPlanV065.isEmpty {
                            Text("Planned total: \\(TalkCheckpoint.time(model.checkpointPlanV065.compactMap { $0.allocatedSeconds }.reduce(0, +)))").monospacedDigit()
                            Text("Record checkpoints at the end of each section. Unallocated sections are not included in the planned total.").font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    Section("Current talk") {''')
change('Text("Checkpoint \\(index + 1)").font(.headline)', 'Text(point.sectionNameV065 ?? "Checkpoint \\(point.ordinalV065 ?? (index + 1))").font(.headline)')
change('''                Text("Elapsed \\(TalkCheckpoint.time(point.elapsed))  •  Section \\(TalkCheckpoint.time(point.segment))").monospacedDigit().font(.subheadline)''', '''                Text("Elapsed \\(TalkCheckpoint.time(point.elapsed))  •  Section \\(TalkCheckpoint.time(point.segment))").monospacedDigit().font(.subheadline)
                if let planned = point.plannedSecondsV065 {
                    let delta = point.segment - planned
                    Text("Planned \\(TalkCheckpoint.time(planned))  •  " + (delta == 0 ? "On time" : "\\(TalkCheckpoint.time(abs(delta))) " + (delta > 0 ? "over" : "under")))
                        .font(.caption).monospacedDigit().foregroundStyle(delta > 0 ? Color.orange : Color.secondary)
                }''')
change('Text("Silent • V0.6.4")', 'Text("Silent • V0.6.5")')

s += r'''

struct CheckpointPlanV065: Codable, Identifiable {
    var id = UUID()
    var name = ""
    var duration = ""
    var label: String? {
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? nil : trimmed
    }
    var allocatedSeconds: Int? {
        let input = duration.trimmingCharacters(in: .whitespacesAndNewlines)
        let parts = input.split(separator: ":", omittingEmptySubsequences: false)
        guard parts.count == 1 || parts.count == 2,
              let minutes = Int(parts[0]), (0...180).contains(minutes) else { return nil }
        var seconds = 0
        if parts.count == 2 {
            guard let value = Int(parts[1]), (0...59).contains(value) else { return nil }
            seconds = value
        }
        let total = minutes * 60 + seconds
        return total > 0 && total <= 10800 ? total : nil
    }
    private static let key = "talkTimer.checkpointPlan"
    static func load() -> [Self] {
        guard let data = UserDefaults.standard.data(forKey: key),
              let decoded = try? JSONDecoder().decode([Self].self, from: data) else { return [] }
        return Array(decoded.prefix(50))
    }
    static func save(_ plan: [Self]) {
        if let data = try? JSONEncoder().encode(plan) { UserDefaults.standard.set(data, forKey: key) }
    }
}

private struct CheckpointPlanEditorV065: View {
    @ObservedObject var model: TimerModel
    var body: some View {
        Form {
            Section {
                Text("Prepare your sections before starting. Each checkpoint records the next section in order. Leave times blank if you only want names.")
                    .font(.subheadline).foregroundStyle(.secondary)
                if !model.canEditCheckpointPlanV065 {
                    Text("Reset the clock before editing the plan. Existing checkpoints will be archived.").font(.caption).foregroundStyle(.secondary)
                }
            }
            Section("Sections") {
                ForEach($model.checkpointPlanV065) { $section in
                    VStack(alignment: .leading, spacing: 6) {
                        TextField("Section name", text: $section.name)
                        TextField("Allocated time (minutes or mm:ss)", text: $section.duration)
                            .keyboardType(.numbersAndPunctuation)
                        if !section.duration.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && section.allocatedSeconds == nil {
                            Text("Enter a time from 0:01 to 180:00, or leave blank.").font(.caption).foregroundStyle(.orange)
                        }
                    }
                }.onDelete { model.checkpointPlanV065.remove(atOffsets: $0) }
                Button { model.checkpointPlanV065.append(CheckpointPlanV065()) } label: {
                    Label("Add section", systemImage: "plus.circle")
                }.disabled(model.checkpointPlanV065.count >= 50)
            }.disabled(!model.canEditCheckpointPlanV065)
            Section("Total allocation") {
                Text(TalkCheckpoint.time(model.checkpointPlanV065.compactMap { $0.allocatedSeconds }.reduce(0, +))).monospacedDigit()
                Text("The plan is saved automatically. It does not change the main timer duration or issue extra alerts.").font(.caption).foregroundStyle(.secondary)
            }
        }.navigationTitle("Talk plan")
    }
}
'''
for a, b in [("MARKETING_VERSION: '0.6.4'", "MARKETING_VERSION: '0.6.5'"), ("CURRENT_PROJECT_VERSION: '18'", "CURRENT_PROJECT_VERSION: '19'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)
p.write_text(s)
project.write_text(t)
print('Applied V0.6.5: optional ready reminder and named checkpoint plan')
