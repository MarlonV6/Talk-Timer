# Talk Timer V0.1 — experimental iPad prototype

1. Create a repository on GitHub (public for standard free hosted runner usage, or private subject to your plan's quota).
2. On Windows extract this ZIP. In GitHub upload all contents, including `.github/workflows/build.yml`. If browser upload omits the hidden folder, use GitHub's Add file > Create new file and enter `.github/workflows/build.yml`, then paste the workflow contents.
3. Open Actions > Build Talk Timer IPA > Run workflow > Run workflow. After success open the run and download TalkTimer-V0.1-IPA under Artifacts. Extract the IPA from the artifact ZIP.
4. Open Sideloadly, connect the iPad, select the IPA, and sign using your usual method. No Apple credentials are needed in GitHub. Enable Developer Mode if prompted.
5. Launch Talk Timer. Select 3 minutes, Start, then Open floating timer. Open JW Library or your usual talk app. Confirm digits continue updating while floating.

## Testing
- Countdown: 03:00 -> 02:59; pause/resume/reset; verify +00:01 after zero.
- Count up: 00:00 -> 00:01; target warnings; unlimited stopwatch.
- Floating window: drag, pinch resize, portrait/landscape, return to app; test pause and resume in PiP.
- Run for 10 minutes and compare to another clock. Test offline.
- Check that other media/audio is unaffected. No audible timer sounds are implemented.

## Limitations
Swift syntax parsed on Linux, but not compiled against Apple SDK or device-tested. Live PiP frame updates in background are experimental; iPadOS may suspend or reject this use. System PiP determines window dimensions and controls. V0.1 uses English, dark theme and fixed 2 min / 1 min / 30 sec warnings; preferences, Spanish, light theme and adjustable thresholds are deferred. Free signing generally requires renewal after seven days. Private GitHub runner usage may incur charges beyond quota. No network access or credentials used by app.
