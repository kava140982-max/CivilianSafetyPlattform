# Hugging Face publication package

This package is prepared for publication as a Hugging Face repository or downloadable archive. The root `README.md` is a bilingual landing page. `README_EN.md` and `README_DE.md` contain the detailed English and German descriptions and execution instructions.

The included image is `assets/MonochromeVisitenkartenaufSchiefer.png`. The license and attribution are in `LICENSE`: Apache License 2.0, with attribution to Apophis-Systems.

The package contains source code, tests, configuration, examples, documentation, and the executed schema-2.0 report. It is licensed under Apache License 2.0; see `LICENSE`. The report records 510 runs over 3 strategies, 17 scenarios, and 10 deterministic seeds per cell.

Before publication, preserve the directory layout. Run `make test`, `make fuzz`, and `make reproduce` from the repository root. Do not describe the simulation as certified aviation, surveillance, civilian-protection, or autonomous-control software. State that the scenario models are research proxies and that measured results are descriptive for the included code, configuration, and seeds.
