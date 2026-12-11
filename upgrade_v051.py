from pathlib import Path
p = Path('Sources/TalkTimer.swift')
s = p.read_text()
def change(a,b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5 baseline: '+a[:120])
    s = s.replace(a,b,1)

change('    private var retryGeneration = 0', '''    private var retryGeneration = 0
    @Published private var advancedNeedsFreshSession = false
    @Published private var advancedPreparing = false
    var canOpenFloating: Bool {
        if engine == "Advanced" {
            return !floatingActive && !opening && !advancedPreparing
        }
        return possible
    }
    private func openFreshAdvanced() {
        guard engine == "Advanced", !floatingActive, !opening, !advancedPreparing else { return }
        guard UIApplication.shared.applicationState == .active else {
            status = "Return to Talk Timer to reopen Advanced"
            return
        }
        retryGeneration += 1
        let generation = retryGeneration
        advancedPreparing = true
        // Retire only after dismissal has completed, never while PiP is active.
        observation?.invalidate(); observation = nil
        pip?.delegate = nil; pip = nil
        callFace = nil; callController = nil
        possible = false
        advancedNeedsFreshSession = true
        status = "Preparing a fresh Advanced window…"
        logPiP("Retired previous Advanced session")
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self = self, self.retryGeneration == generation, self.engine == "Advanced" else { return }
            self.prepare()
            self.waitForAdvanced(generation, attempts: 40)
        }
    }
    private func waitForAdvanced(_ generation: Int, attempts: Int) {
        guard retryGeneration == generation, engine == "Advanced", advancedPreparing else { return }
        guard UIApplication.shared.applicationState == .active else {
            advancedPreparing = false
            status = "Advanced preparation paused; reopen from Talk Timer"
            logPiP("Fresh session cancelled: app not active")
            return
        }
        // The source view may not yet have been attached when returning to the app.
        if pip == nil { prepare() }
        if let controller = pip, controller.isPictureInPicturePossible {
            advancedNeedsFreshSession = false
            advancedPreparing = false
            possible = true
            logPiP("Fresh Advanced controller ready")
            float()
            return
        }
        guard attempts > 0 else {
            advancedPreparing = false
            status = "Advanced not ready — tap Open floating timer to retry"
            logPiP("Fresh session readiness timed out")
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { [weak self] in
            self?.waitForAdvanced(generation, attempts: attempts - 1)
        }
    }
    private func advancedDidClose() {
        advancedNeedsFreshSession = true
        logPiP("Advanced closed; next open will create a new session")
        guard retryOnce else { return }
        retryOnce = false
        let generation = retryGeneration
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [weak self] in
            guard let self = self, self.retryGeneration == generation,
                  self.engine == "Advanced", !self.floatingActive, !self.opening,
                  UIApplication.shared.applicationState == .active, self.running else { return }
            self.logPiP("One-shot foreground retry with fresh controller")
            self.openFreshAdvanced()
        }
    }''')
change('        retryGeneration += 1\n        retryOnce = false\n        engine = value', '''        retryGeneration += 1
        advancedPreparing = false
        advancedNeedsFreshSession = false
        retryOnce = false
        engine = value''')
change('        guard possible, !floatingActive, !opening else { return }\n        retryGeneration += 1', '''        if engine == "Advanced" {
            guard !advancedPreparing, !floatingActive, !opening else { return }
            if advancedNeedsFreshSession || pip == nil || pip?.isPictureInPicturePossible != true {
                openFreshAdvanced()
                return
            }
            possible = true
        }
        guard possible, !floatingActive, !opening else { return }
        retryGeneration += 1''')
change('        recoverIfArmed(controller)\n    }', '''        if configuredEngine == "Advanced" {
            advancedDidClose()
        } else {
            recoverIfArmed(controller)
        }
    }''')
change('{ opening = false; floatingActive = false; retryOnce = false; status = "PiP failed: " + error.localizedDescription + " — try Standard"; logPiP("Start failed: " + error.localizedDescription) }', '''{
        guard pip === pictureInPictureController else { return }
        opening = false; floatingActive = false; retryOnce = false
        if configuredEngine == "Advanced" {
            advancedPreparing = false
            advancedNeedsFreshSession = true
            status = "Advanced start failed — tap Open to retry"
        } else {
            status = "PiP failed: " + error.localizedDescription + " — try Standard"
        }
        logPiP("Start failed: " + error.localizedDescription)
    }''')
change('if !self.floatingActive && !self.opening { self.status', 'if !self.floatingActive && !self.opening && !self.advancedPreparing && !(self.engine == "Advanced" && self.advancedNeedsFreshSession) { self.status')
change('.disabled(!model.possible || model.floatingActive)', '.disabled(!model.canOpenFloating || model.floatingActive)')
change('.disabled(!model.possible).font(.title3)', '.disabled(!model.canOpenFloating).font(.title3)')
change('        pip?.startPictureInPicture()\n    }', '''        pip?.startPictureInPicture()
        if configuredEngine == "Advanced" {
            let generation = retryGeneration
            DispatchQueue.main.asyncAfter(deadline: .now() + 6) { [weak self] in
                guard let self = self, self.retryGeneration == generation,
                      self.engine == "Advanced", self.opening else { return }
                if self.pip?.isPictureInPictureActive == true {
                    self.opening = false
                    self.floatingActive = true
                    self.status = "Floating timer active • Advanced"
                    self.logPiP("Start watchdog: active session confirmed")
                } else {
                    self.opening = false
                    self.floatingActive = false
                    self.advancedNeedsFreshSession = true
                    self.status = "Advanced start timed out — tap Open to retry"
                    self.logPiP("Start watchdog timed out")
                }
            }
        }
    }''')
change('Text("Silent • V0.5")','Text("Silent • V0.5.1")')
change('                        Picker("Preferred proportions", selection: $model.advancedAspect)', '''                        Text("If Advanced closes, return to Talk Timer and tap Open floating timer. A fresh session is prepared without resetting the clock. iPadOS still controls tap dismissal.").font(.caption).foregroundStyle(.secondary)
                        Picker("Preferred proportions", selection: $model.advancedAspect)''')
project = Path('project.yml')
t = project.read_text()
for a,b in [("MARKETING_VERSION: '0.5'", "MARKETING_VERSION: '0.5.1'"), ("CURRENT_PROJECT_VERSION: '5'", "CURRENT_PROJECT_VERSION: '6'")]:
    if t.count(a) != 1: raise SystemExit('Unexpected project version: '+a)
    t = t.replace(a,b,1)
p.write_text(s)
project.write_text(t)
print('Applied Talk Timer V0.5.1 Advanced session recovery')
