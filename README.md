# Talk Timer V0.2 — Appearance customization

Update the existing GitHub repository by replacing `Sources/TalkTimer.swift`, `project.yml`, and `.github/workflows/build.yml`. Optionally replace this README. Commit the changes, then open Actions > Build Talk Timer IPA > Run workflow. Download TalkTimer-V0.2-IPA from the successful run, extract the IPA, and install with Sideloadly as before. The bundle identifier is unchanged; keep a copy of the V0.1 IPA for rollback.

## Changes
- Neon green default, ten presets, native iOS color picker (including sliders), and validated HEX input.
- Custom colors for existing warning thresholds: 2 minutes, 1 minute, 30 seconds/overtime. Unlimited stopwatch uses the normal color.
- Standard/digits-only rendering, background brightness control, persistent appearance preferences, restore defaults.
- Landscape layout places timer and controls side by side; portrait retains stacked layout.
- Existing sample-buffer Picture-in-Picture mechanism, timing, playback delegate, presets and silent operation preserved.

## Limitations
True transparency over other apps is not implemented: the system PiP window controls compositing. Background brightness is an opaque color adjustment, not opacity. Existing system playback controls remain; no private APIs used. Swift syntax parsed on Linux; Apple SDK build and physical iPad regression tests are still required.

## Device checklist
- Install and launch, check gear/settings sheet, presets, native picker, HEX and invalid HEX rejection.
- Check warning colors near thresholds and overtime; verify unlimited mode.
- Check digits-only mode, background brightness, settings persistence and restore defaults.
- Test countdown/count up, all presets, custom target, start/pause/resume/reset.
- Test PiP over JW Library/PDF, drag, pinch, orientation changes, background timing accuracy over 30 minutes, silent operation.
- Verify landscape button visibility and portrait layout.
