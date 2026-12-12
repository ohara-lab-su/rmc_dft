# RMC Execution Tutorial

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/rmc_dft/en/tutorials/rmc.html)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/rmc_dft/ja/tutorials/rmc.html)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)

Use `rmc_util install` to copy the standalone `rmc.py`, `rmc_init.py`, and `config.yml`. If sharing a directory with a combined calculation, use a single `config.yml` with settings for both workflows.

> Applies to: **rmc_dft v0.6.13**
>
> This tutorial explains the basic procedure for running RMC_POT independently by executing `rmc.py` directly.

## 1. Overview

`rmc.py` runs RMC_POT on the current `*.cfg` structure.

RMC input parameters are specified in `rmc_init.py`.

The basic workflow is:

```text
config.yml
    |
    +--> RmcPotDat
    |
rmc_init.py
    |
    +--> run_rmc_init()
            |
            +--> Initialize *.dat
            +--> Set RMC parameters
    |
rmc.py
    |
    +--> run_rmc()
            |
            +--> Execute RMC_POT
            +--> Save to logN_rmc
```

## 2. Required Files

At minimum, prepare the following files in the calculation directory:

```text
config.yml
rmc.py
rmc_init.py
aaa.cfg
```

The `aaa` part depends on `cfg_name` in `config.yml`.

The RMC_POT executable, experimental data, and any other files referenced by `config.yml` or `*.dat` are also required.

## 3. `rmc_init.py`

When `rmc.py` is launched directly, the following function is called before execution:

```python
run_rmc_init(
    config=config_,
    rmc_dat=rmc_dat_,
    logger=logger_,
)
```

RMC parameter changes should generally be defined in `rmc_init.py`, rather than in `rmc.py`.

For example, use setters:

```python
rmc_dat.set_density(0.0570880440)

rmc_dat.set_maximum_moves(
    [
        0.01,
        0.01,
        0.01,
        0.01,
    ]
)

rmc_dat.set_sigma_factor(0.05)
rmc_dat.set_moveout_option(True)
rmc_dat.set_time_and_save(15, 1)
```

Free-format settings, including COORD, SNC/Qn, and angular constraints, are also configured in `rmc_init.py`.

## 4. `rmc_dat.init()`

`run_rmc_init()` first calls `RmcPotDat.init()`.

The bundled `rmc_init.py` generates a new fixed-format DAT for a standard run. To use an existing DAT, enable the existing-input block near the top of the script. For SNC/Qn or another feature that requires free format, switch the format and enable the corresponding settings. After initialization, use the `set_*()` methods to configure the calculation.

Thus, `init()` and the setters have distinct responsibilities.

## 5. Execution

Run:

```bash
python rmc.py
```

`rmc.py` applies `rmc_init.py` and then executes RMC_POT.

## 6. Log Directories

The standalone `rmc.py` launcher leaves calculation outputs in the working directory. To archive them, call `RmcPot.postprocess(log_dir=...)` explicitly or enable `postprocess=True` in the launcher. With archiving enabled and no destination specified, the runner selects the next number from the `logN_rmc` history. In a coupled run, `rmc_dft` assigns the shared RMC and DFT sequence number.

## 7. Ctrl+C

If postprocessing was enabled at launch, the `rmc_util` runner `run_rmc()` archives partial results in its `finally` block even when Ctrl+C interrupts execution. For coupled runs, see [Restart](rmc_dft.md).

## 8. `CONTINUE_NUMBERED_INIT`

`rmc_init.py` contains:

```python
CONTINUE_NUMBERED_INIT = False
```

This setting is effectively unused when `rmc_init.py` is used for standalone RMC execution.

It matters when `rmc_vasp_script.py` or `rmc_vasp_script_sequence.py` uses a numbered initialization file:

```text
rmc_init_N.py
```

See `rmc_dft.md` and `rmc_dft_sequence.md` for details.

## 9. Typical Parameters to Edit

Normally, edit `rmc_init.py` rather than `rmc.py` to change RMC conditions.

Typical settings include:

```text
density
cutoff
maximum move
sigma
moveout
RMC time / save interval
experimental range
r spacing
experimental data
FNC / topology
COORD
SNC / Qn
angle constraint
```

The basic design separates execution control from input-parameter configuration, keeping calculation conditions in the initialization file.
