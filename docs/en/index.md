# rmc_dft

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/rmc_dft/en/index.html)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/rmc_dft/ja/index.html)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)

`rmc_dft` coordinates an iterative workflow that models structures against experimental data with RMC_POT and relaxes them with VASP using energies and atomic forces.

## Package responsibilities

| Package | Responsibility |
| --- | --- |
| `rmc_dft` | Structure transfer between RMC and VASP, iteration, restart, manual sequencing, shared configuration, and analysis examples |
| [`rmc_util`](https://ohara-lab-su.github.io/rmc_util/en/) | RMC_POT DAT, FNC, and TOP inputs, standalone execution, and log, FIT, HST, and PPCF analysis |
| [`vasp_util`](https://ohara-lab-su.github.io/vasp_util/en/) | VASP input preparation, standalone execution, result archiving, and analysis of POSCAR, OUTCAR, and trajectories |

The RMC_POT and VASP implementations were extracted from the original `rmc_dft` in stages. Import each API from its owning package in new code. Compatibility re-exports cover selected names.

```python
from rmc_dft import Config, RmcDft
from rmc_util import RmcPot, RmcPotDat
from vasp_util import Vasp, VaspIncar, VaspPoscar
```

VASP-to-CFG conversion lives in `rmc_dft.util` and CFG-to-VASP conversion in `rmc_util.util`. `poscar2cfg()` reads the POSCAR-format source once through `VaspPoscar`, which uses its existing coordinate conversion for Cartesian input. `poscar2cfg()` uses the pre-split half-cell and `2x − 1` coordinate conversions and preserves the atom-type order and CFG v3 output format. In the reverse direction, the original `rmc_util.util.cfg2poscar.cfg2poscar()` routine reads the CFG, converts the half-cell vectors and centered coordinates, and writes the named Direct-format VASP4 or VASP5 `.vasp` file. After archiving the RMC results, the RMC-DFT runner copies that file to `POSCAR` for the next VASP stage. The legacy `rmc_dft.rmc_pot` and `rmc_dft.vasp` namespaces keep the existing class and submodule import paths available.

POSCAR-to-CFG conversion expects VASP5-format input with an element-symbol line. If a CFG was written in VASP4 format by omitting `element_info`, supply the element symbols in CFG type order when exporting it for further conversion.

Standard startup and continuation from a manual sequence share the same alternating loop. The existing `RmcDft.run()` API accepts prepared inputs and delegates ordering and shared numbering to the same runner. Numbered init files and `restart` are handled by the standard and manual launchers.

## Installation and script setup

Python 3.10 or later is required. Combined calculations also require separate RMC_POT and VASP installations.

```bash
pip install rmc-dft
rmc_dft install list
rmc_dft install run
```

`list` shows each bundled file with its category and a one-line description. `install <category>` copies the contents of the selected category to the current directory. Categories are `analyze`, `check`, `edit`, `job`, `make`, `plot`, `run`, and `tools`. `install all` copies all files into their category directories. Copies are selected by category. The command stops before copying if any destination exists. Use `--force` to overwrite.

The standalone RMC plotting scripts `plot_fit.py`, `plot_hst.py`, `plot_ppcf.py`, and `plot_ppcf2.py` are available from `rmc_util` 0.1.12. Scripts for comparing multiple runs or plotting combined RMC–VASP convergence remain available through `rmc_dft install plot`.

## Preparing and running a combined calculation

1. Run `rmc_dft install run`. In the copied `config.yml`, set the structure name, experimental data, executable paths, and VASP execution mode. For a fresh run, prepare `POSCAR0`, the RMC experimental data, and VASP's INCAR, KPOINTS, and POTCAR.
2. For a fresh run, generate the DAT file with `run_rmc_init()` in `rmc_init.py`. The standard and manual runners default to fixed format for new DAT files. To reuse an existing DAT, select it explicitly in the init script. For SNC/Qn or another feature that requires free format, select that format and enable the corresponding settings. To configure VASP, supply `run_vasp_init()` in `rmc_vasp_init.py`. The `rmc_init.py` from `rmc_util` and `vasp_init.py` from `vasp_util` are starting points. Save the VASP file under the name the combined runner reads, `rmc_vasp_init.py`. The `scripts/run/` category supplies the shared configuration and sequence template. Prepare integration init files separately.
3. Launch the runner from the working directory.

```bash
python -m rmc_dft.runners.rmc_vasp_script
```

The RMC_DFT runner converts the RMC CFG to `POSCAR` for VASP, then converts `CONTCAR` to CFG for the next RMC run. RMC_DFT assigns the shared sequence number, and each engine archives its results in `logNN_rmc` or `logNN_dft`. Pass `restart` to the same module to select the next stage from the latest directory matching the numbering rule. Numbered init files (`rmc_init_N.py` and `rmc_vasp_init_N.py`) are read immediately before the matching run. Set `CONTINUE_NUMBERED_INIT` to keep those settings active in subsequent runs.

For a manual sequence, edit `manual_sequence` and `continue_rmc_dft` in `rmc_vasp_script_sequence_dat.py`, then run `python -m rmc_dft.runners.rmc_vasp_script_sequence`. Prepare the referenced numbered init files in the working directory.

The `RmcDft` class provides a Python API for alternating runs. The runners above manage numbered init files, restart, and manual sequencing. RMC_POT and VASP are the implemented backends. The longer-term design allows for other RMC engines and structural relaxation using machine-learned potentials.

## Using existing examples

Some analysis and constraint-generation examples still reflect the package split. The examples under `analyze/` and `check/check_rmc_*.py` refer to moved modules. `make/make_analyze_qn.py` and `make/make_qn_fnc_top.py` reference separate `qn` modules. The PBS examples under `job/` have cluster-specific settings and an older local launcher path. Adapt those examples to your cluster and the current runner entry point.

```{toctree}
:maxdepth: 2
:hidden:

tutorials/index
api/modules
```
