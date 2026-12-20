# Accessibility at SKNY LABS — sknyRF

We want people to be able to explore radar imaging, build the rail and contribute to sknyRF using the tools that work for them. We aim to keep instructions in plain text, describe important visual results in words and preserve keyboard access to the simulator. We welcome reports about barriers in the software, documentation and physical design.

## Supported environments and access options

- **Documentation** — Read the [README](README.md) on GitHub or open it locally as plain text. It includes part names, dimensions, print quantities and a description of the example heatmap.
- **Simulator** — Use a keyboard and a Python 3 terminal with the [required packages](requirements.txt). From the repository folder, run `python skny_sar_scanner.py --sim`. No radio, printer or physical movement is required. The terminal lists each simulated target’s coordinates and the distance to its nearest reconstructed peak in millimeters.
- **Physical rail** — The carriage has 30 mechanical stops spaced 10 mm apart. The experimental live capture workflow displays the notch number and position in the terminal and waits for Enter after each move.

## Known limitations

- The PNG heatmap uses color to show signal intensity. The simulator’s text summary describes the known targets but does not convey the entire image. Reconstruction of saved scans does not provide an equivalent text summary.
- Viewing STL geometry and checking part fit may require visual inspection. The parts table provides measurements but cannot describe every surface or clearance.
- Assembly and live scanning require manual positioning. A second person can move the carriage while the operator follows the prompts. Live capture has not been verified on hardware.
- We have not verified specific operating system, browser, screen reader or other assistive technology combinations. We make no formal accessibility conformance claim.

## Report a barrier

[Open an accessibility issue](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/issues/new?title=Accessibility%3A%20) or [start a discussion](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/discussions). Both are public and require a GitHub account. A short description is enough.

If you can, include the page, command or part involved, what you were trying to do, what got in the way and what would help. Device or assistive technology details are optional. You do not need to share medical information, screenshots or personal files.

For example, “When I reconstruct a saved scan, the terminal gives me a filename. I need a text summary of the strongest peaks to interpret the result.”

For security-sensitive reports, follow the [security policy](SECURITY.md). To propose a fix, see [Contributing](CONTRIBUTING.md).
