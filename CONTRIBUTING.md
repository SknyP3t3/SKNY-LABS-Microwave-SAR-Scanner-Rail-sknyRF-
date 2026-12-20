# Contributing to sknyRF

You can contribute a reproducible bug report, a print measurement, a clearer diagram or a code change. No radio hardware is required to work on the simulator.

Read the [code of conduct](CODE_OF_CONDUCT.md). Follow the [security policy](SECURITY.md) for suspected vulnerabilities. Keep sensitive details out of public issues and pull requests.

## Choose a starting point

- [Report a bug, print problem or feature idea](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/issues/new/choose). Search existing issues first and add evidence to a matching report.
- Use [Discussions](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/discussions) for setup questions or early design ideas.
- For changes, fork the repository, create a branch from the latest `main` and keep each pull request focused on one problem.

## Check your work

**Simulator** — From the repository root in an activated Python virtual environment, run

```sh
python -m pip install -r requirements.txt
python skny_sar_scanner.py --sim
```

Check that `sar_sim_demo_output.png` is created and compare the two reconstructed targets with the [reference image](sar_sim_5800mhz.png). Explain any differences. Keep generated files out of the commit unless you intend to update the reference.

**Printable parts** — Identify the changed STL, units and mating surfaces. Check dimensions, orientation and clearance in a slicer or CAD tool. For a physical test, include printer, material, layer height and measurements. Label digital checks and physical prints separately.

**Live capture** — This path is experimental. State what you tested and what remains unverified. Only use authorized equipment. Synthetic data is welcome.

**Documentation** — Check relative links and commands against the repository root. Preview Markdown before submitting.

## Submit a pull request

Explain the change, link related issues and include the checks you ran. Mark skipped tests explicitly. Remove personal paths, device addresses, credentials and private scan data. Include only material you have permission to contribute under the [MIT license](LICENSE).
