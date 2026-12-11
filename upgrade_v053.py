from pathlib import Path
p=Path('Sources/TalkTimer.swift'); s=p.read_text()
def change(a,b):
    global s
    if s.count(a)!=1: raise SystemExit('Unexpected V0.5.2 baseline: '+a[:120])
    s=s.replace(a,b,1)
change('    @Published var cleanStyle = 1', '''    @Published var cleanStyle = 1
    @Published var advancedControlStyle = -1
    private var activeHybridSize = CGSize(width: 640, height: 480)
    var hybridSize: CGSize {
        let size = advancedSize
        return CGSize(width: 640, height: (640 * size.height / size.width).rounded())
    }
    func changeAdvancedControlStyle(_ value: Int) {
        guard canResetAdvanced else { return }
        advancedControlStyle = value
        resetAdvancedEngine()
    }''')
change('if engine == "Clean" && cleanStyle != 0 && p.responds(to: NSSelectorFromString("setControlsStyle:")) {','if (engine == "Clean" || engine == "Hybrid") && cleanStyle != 0 && p.responds(to: NSSelectorFromString("setControlsStyle:")) {')
change('        p.delegate = self\n        p.requiresLinearPlayback = true','''        if engine == "Advanced", advancedControlStyle >= 0,
           p.responds(to: NSSelectorFromString("setControlsStyle:")) {
            p.setValue(NSNumber(value: advancedControlStyle), forKey: "controlsStyle")
            logPiP("Experimental Advanced control style: \\(advancedControlStyle)")
        }
        p.delegate = self
        p.requiresLinearPlayback = true''')
change('        activeCompact = compactPiP','''        activeCompact = compactPiP
        if configuredEngine == "Hybrid" { activeHybridSize = hybridSize }''')
change('        let width = 640, height = (floatingActive ? activeCompact : compactPiP) ? 216 : 360','''        let hybrid = configuredEngine == "Hybrid"
        let size = (floatingActive || opening) ? activeHybridSize : hybridSize
        let width = 640, height = hybrid ? Int(size.height) : ((floatingActive ? activeCompact : compactPiP) ? 216 : 360)''')
change('            context.setFillColor(backgroundColor.cgColor); context.fill(CGRect(x: 0, y: 0, width: width, height: height))','''            context.setFillColor((hybrid ? advancedColor : backgroundColor).cgColor); context.fill(CGRect(x: 0, y: 0, width: width, height: height))''')
change('            if digitsOnly || height < 300 {','''            if hybrid {
                let w = CGFloat(width), h = CGFloat(height), side = min(w,h)
                let center = CGPoint(x: w/2, y: h/2)
                let ring = experimentalRing && !digitsOnly && (countdown || !unlimited) && h >= w * 0.55
                if ring {
                    let radius = side * 0.43
                    context.setLineWidth(max(1, side * 0.025 * CGFloat(advancedRingScale)))
                    context.setLineCap(.round)
                    context.setStrokeColor(UIColor.gray.withAlphaComponent(0.4).cgColor)
                    context.addEllipse(in: CGRect(x: center.x-radius, y: center.y-radius, width: radius*2, height: radius*2)); context.strokePath()
                    if progress > 0 {
                        context.setStrokeColor(tint.cgColor)
                        context.addArc(center: center, radius: radius, startAngle: -.pi/2, endAngle: -.pi/2 + 2 * .pi * progress, clockwise: false); context.strokePath()
                    }
                }
                let base = side * (ring ? 0.22 : 0.48) * CGFloat(advancedDigitScale)
                let font = UIFont.monospacedDigitSystemFont(ofSize: base, weight: .bold)
                let measured = (display as NSString).size(withAttributes: [.font: font])
                let fitted = UIFont.monospacedDigitSystemFont(ofSize: base * min(1, (ring ? side*0.75 : w*0.91)/max(1,measured.width)), weight: .bold)
                let textHeight = (display as NSString).size(withAttributes: [.font: fitted]).height
                draw(display, y: (h-textHeight)/2, font: fitted, color: tint)
                if !digitsOnly && h >= w*0.55 {
                    let labelFont = UIFont.systemFont(ofSize: side*0.065, weight: .medium)
                    draw(countdown ? "REMAINING" : "ELAPSED", y: h*0.18, font: labelFont, color: .lightGray)
                    if !running { draw("PAUSED", y: h*0.76, font: labelFont, color: .lightGray) }
                    else if remaining < 0 && (countdown || !unlimited) { draw("OVERTIME", y: h*0.76, font: labelFont, color: .lightGray) }
                }
            } else if digitsOnly || height < 300 {''')
change('                        Text("Advanced").tag("Advanced")','''                        Text("Advanced").tag("Advanced")
                        Text("Hybrid — Talk Lock trial").tag("Hybrid")''')
change('                    if model.engine == "Clean" {','                    if model.engine == "Clean" || model.engine == "Hybrid" {')
change('        if engine == "Clean" { selectEngine("Clean") }','        if engine == "Clean" || engine == "Hybrid" { selectEngine(engine) }')
change('                    if model.engine == "Advanced" {\n                        Text("After Advanced closes,', '''                    if model.engine == "Advanced" || model.engine == "Hybrid" {
                        if model.engine == "Hybrid" {
                            Text("Talk Lock trial: uses Clean's media renderer with Advanced visuals. System dismissal is still possible; this is not an OS-level lock.").font(.caption).foregroundStyle(.secondary)
                        } else {
                        Text("After Advanced closes,''')
change('                        Picker("Preferred proportions", selection: $model.advancedAspect)', '''                        }
                        Picker("Preferred proportions", selection: $model.advancedAspect)''')
change('                        Text("Requested background opacity:', '''                        if model.engine == "Advanced" {
                        Picker("Advanced control experiment", selection: Binding(get: { model.advancedControlStyle }, set: { model.changeAdvancedControlStyle($0) })) {
                            Text("Original (default)").tag(-1)
                            Text("System (0)").tag(0)
                            Text("Experimental (1)").tag(1)
                            Text("Experimental (2)").tag(2)
                        }.disabled(!model.canResetAdvanced)
                        Text("Undocumented styles; may dismiss or change controls. Reset and reopen to test. Original preserves V0.5.2 behavior.").font(.caption).foregroundStyle(.secondary)
                        Text("Requested background opacity:''')
# Close Advanced-only opacity block before the shared engine section ends.
change('                        Text("V0.4 testing showed no true transparency. This still requests content alpha only. Close and reopen PiP to change preferred size.").font(.caption).foregroundStyle(.secondary)', '''                        Text("V0.4 testing showed no true transparency. This still requests content alpha only. Close and reopen PiP to change preferred size.").font(.caption).foregroundStyle(.secondary)
                        } else {
                            Text("Hybrid background is opaque. Compact proportions omit the ring to keep digits readable.").font(.caption).foregroundStyle(.secondary)
                        }''')
change('Text("Silent • V0.5.2")','Text("Silent • V0.5.3")')
project=Path('project.yml'); t=project.read_text()
for a,b in [("MARKETING_VERSION: '0.5.2'", "MARKETING_VERSION: '0.5.3'"), ("CURRENT_PROJECT_VERSION: '7'", "CURRENT_PROJECT_VERSION: '8'")]:
    if t.count(a)!=1: raise SystemExit('Unexpected project version: '+a)
    t=t.replace(a,b,1)
p.write_text(s); project.write_text(t)
print('Applied Talk Timer V0.5.3 Hybrid and Advanced control experiment')
