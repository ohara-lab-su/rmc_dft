# VASP Execution Tutorial

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/rmc_dft/en/tutorials/dft_vasp.html)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/rmc_dft/ja/tutorials/dft_vasp.html)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)

For standalone execution, use `vasp_util install` to copy `vasp.py` and `vasp_init.py`, and provide `config.yml`. For the combined runner, name the initialization file `rmc_vasp_init.py` or `rmc_vasp_init_N.py` for a numbered run.

> Applies to: **rmc_dft v0.6.13**
>
> This tutorial describes running VASP independently by executing `vasp.py` directly, as well as using `vasp_init.py`.

## 1. Overview

`vasp.py` runs VASP using existing VASP input files.

VASP input conditions are specified in `vasp_init.py`.

```text
config.yml
    |
vasp_init.py
    |
    +--> KPOINTS
    +--> POTCAR
    +--> VaspIncar.init()
    +--> Set INCAR tags
    |
vasp.py
    |
    +--> run_vasp()
            |
            +--> Execute VASP
            +--> postprocess
            +--> Save to logN_dft
```

## 2. Required Files

A typical setup includes:

```text
config.yml
vasp.py
vasp_init.py
POSCAR
```

`INCAR`, `KPOINTS`, and `POTCAR` can either be provided as existing files or prepared by the initialization script.

## 3. `vasp_init.py`

When `vasp.py` is launched directly, the following function is called before VASP execution:

```python
run_vasp_init(
    config=config_,
    vasp_incar=vasp_incar_,
    logger=logger_,
)
```

### KPOINTS

The current initialization script creates `KPOINTS` only if it does not already exist:

```python
if not os.path.exists("KPOINTS"):
    ...
```

An existing `KPOINTS` file is used unchanged.

### POTCAR

Likewise, `POTCAR` is created only when it is absent.

Element information is taken from `config.element_info`.

### INCAR

For INCAR, first execute:

```python
vasp_incar.init()
```

This initialization corresponds to `rmc_dat.init()` on the RMC side.

## 4. `VaspIncar.init()`

In v0.6.13, VASP also has an explicit initialization procedure.

Its basic behavior is:

```text
INCAR exists
    -> Read the existing INCAR
    -> init() itself does not rewrite it

INCAR does not exist
    -> Create an initial INCAR

Already initialized
    -> init() does not initialize again
```

After initialization, explicitly configured tags are set in `vasp_init.py`, for example:

```python
vasp_incar.set_tag("EDIFF", 1e-4)
vasp_incar.set_tag("EDIFFG", 1e-3)
vasp_incar.set_tag("ISMEAR", 0)
vasp_incar.set_tag("SIGMA", 0.1)
vasp_incar.set_tag("NSW", 30)
vasp_incar.set_tag("ISIF", 2)
vasp_incar.set_tag("IBRION", 2)
```

Importantly, **the initialization script is not skipped when an existing `INCAR` is present**.

The existing INCAR is loaded as the initial input, and the setters in `vasp_init.py` are then applied.

## 5. Execution

Run:

```bash
python vasp.py
```

The execution mode normally comes from `run_mode` in `config.yml`.

Inside `run_vasp()`, VASP is launched using:

```python
if run_mode is None:
    run_mode = config.run_mode
```

## 6. Postprocessing

With `postprocess_mode=True`, the standalone launcher calls `postprocess()` after VASP succeeds. To archive the run and save the relaxed structure directly, call:

```python
vasp.postprocess(
    cfg_name=config.vasp_name,
)
```

Postprocessing saves the relaxed structure as `POSCAR` and a named `.vasp` file. Before writing the new structure, postprocessing archives VASP outputs and the original `POSCAR`. Pass `log_dir` to select the archive location. In a coupled run, `rmc_dft` then uses `contcar2cfg()` to write the next RMC input CFG from `CONTCAR`.

## 7. Log Directories

Set `postprocess_mode=True` for standalone archiving and structure saving, with `log_dir_vasp` to override the selected destination. For archiving only, call `vasp.backup(log_dir=...)`. For a coupled run, `rmc_dft` chooses the archive destination with:

```python
next_log_dir_name("dft")
```

For example:

```text
log0_dft
log1_dft
log2_dft
...
```

In RMC-DFT operation, the numeric part is a shared sequence number across RMC and DFT.

## 8. `CONTINUE_NUMBERED_INIT`

`vasp_init.py` contains:

```python
CONTINUE_NUMBERED_INIT = False
```

This is normally unused when `vasp.py` is run independently.

When invoked through `rmc_vasp_script.py` / `rmc_vasp_script_sequence.py` with a numbered initialization file:

```text
rmc_vasp_init_N.py
```

it determines whether the numbered initialization file continues to be used for subsequent VASP runs.

## 9. General Editing Guidelines

To change VASP conditions, edit `vasp_init.py` rather than the main `vasp.py` script.

For example:

```text
EDIFF
EDIFFG
ISTART
ISMEAR
SIGMA
NELM
NSW
ISIF
IBRION
LREAL
ISPIN
ALGO
KPAR
NCORE
NSIM
```

The responsibilities are separated: `vasp.py` handles execution, while `vasp_init.py` defines input conditions.
