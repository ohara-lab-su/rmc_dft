# RMC-DFT Execution Tutorial

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/rmc_dft/en/tutorials/rmc_dft.html)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/rmc_dft/ja/tutorials/rmc_dft.html)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Frmc_dft-181717?logo=github)](https://github.com/ohara-lab-su/rmc_dft/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/rmc_dft/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)

Use `rmc_dft install run` to copy the combined configuration. Execution is provided by the installed `rmc_dft.runners` package. Keep the configuration, simulation inputs, and any init files in the working directory.

> Applies to: **rmc_dft v0.8.0 and later**
>
> This tutorial describes the standard automated RMC → VASP → RMC → VASP ... workflow using `rmc_vasp_script.py`, including the use of `rmc_init_N.py` and `rmc_vasp_init_N.py`.

## 1. Basic Operation

`rmc_vasp_script.py` alternates between RMC and VASP calculations.

Conceptually:

```text
RMC
 |
 v
DFT(VASP)
 |
 v
RMC
 |
 v
DFT(VASP)
 |
 ...
```

The structure obtained from RMC is passed to VASP, and the structure obtained from VASP is returned to the next RMC calculation.

The standard and manual scripts call `rmc_dft.runners.run_rmc()` and `rmc_dft.runners.run_vasp()`. RMC archives through `RmcPot.postprocess()` and `RmcPotLog.backup_result()`. VASP archives through `Vasp.postprocess(log_dir=...)`, `Vasp.backup()`, and `VaspLog.backup_result()`. Each stage archives its files before converting the structure for the next calculation.

## 2. Shared Sequence Numbers

RMC and DFT use **one shared sequence number per calculation**, including when two or more consecutive stages use the same engine.

For example:

```text
log0_rmc
log1_dft
log2_rmc
log3_dft
log4_rmc
log5_dft
```

The runner increments the highest number in `logN_rmc` and `logN_dft` directories at the top level of the working directory. Without history it starts at 0. Display padding follows the widest existing log number and grows as needed. For example, an RMC stage after `log07_dft` uses `log08_rmc` and looks for `rmc_init_8.py`. The runner passes the resulting archive path to the engine.

Version 0.4.11 introduced stage-by-stage numbering in place of paired RMC and DFT numbers. A normal start also continues numbering from existing logs, while starting the calculation from `POSCAR0`.

## 3. Normal Start

Start normally with:

```bash
python -m rmc_dft.runners.rmc_vasp_script
```

A normal start creates the initial CFG from:

```text
POSCAR0
   |
   +--> POSCAR
           |
           +--> initial CFG
```

Execution then begins with RMC.

For a fresh run, generate the DAT file in the working directory's `rmc_init.py`. Fixed format is the default. To reuse a DAT file or use free format for a feature such as SNC/Qn, select it explicitly in the init script.

The bundled PBS examples `job_hpcs2024_node1.sh` and `job_hpcs2024_node2.sh` run the local `rmc_vasp_script.py` if present. Otherwise they launch the installed module with `python -m rmc_dft.runners.rmc_vasp_script`. Both commands accept `restart` as shown in the next section.

Use the existing conversion script to create a CFG from a Cartesian POSCAR. It reads Cartesian coordinates directly, and the second argument is the output basename.

```bash
python conv_poscar2cfg.py input.vasp aaa
```

## 4. Restart

Restart with:

```bash
python -m rmc_dft.runners.rmc_vasp_script restart
```

After a latest `logN_rmc`, the next stage is VASP. After a latest `logN_dft`, it is RMC. Restart uses the names to select a stage and does not restore files from the archives. Check the working-directory `POSCAR` before resuming with VASP, or the current CFG and other inputs before resuming with RMC.

When Ctrl+C interrupts RMC in a coupled run, the runner waits for the solver to exit and for archiving, then updates the working-directory `POSCAR` from the current CFG if that stage archived a CFG. If conversion fails, the runner logs a warning. Check the working structure before restarting.

For example, after stopping at `log08_rmc`, check that the archive contains the updated CFG and that the working `POSCAR` reflects that structure. Restart then runs VASP in `log09_dft` and loads `rmc_vasp_init_9.py` if present. The presence of a CFG alone does not prove that the solver updated it; check the structure if the final write is uncertain.

A coupled run stops if RMC, VASP, or a structure handoff fails. Before restarting, check the failed step and prepare the structure and inputs for the next calculation in the working directory.

A log name does not prove the stage finished. For example, RMC also archives on interruption. Restart uses the same directory filter as numbering: top-level directories named `logN_rmc` or `logN_dft`. Old histories with the same number for RMC and DFT can still make stage selection ambiguous.

Restarting does not disable initialization files. The same initialization-file selection rules apply as in normal execution.

In particular, even when numbered VASP initialization files are not used, the normal:

```text
rmc_vasp_init.py
```

is applied after restart.

## 5. Standard Initialization Files

Normal input conditions are defined in:

```text
rmc_init.py
rmc_vasp_init.py
```

By default, RMC runs use `rmc_init.py`, and VASP runs use `rmc_vasp_init.py`.

Initialization files are loaded from disk immediately before each run, so they can be edited during a long RMC-DFT calculation.

For example, changing `sigma` or `maximum move` in:

```text
rmc_init.py
```

while the calculation is running causes the updated settings to be loaded for the next RMC run that uses that file.

The same applies to VASP initialization files.

## 6. Numbered Initialization Files

To use different conditions at a specific sequence number, create:

```text
rmc_init_N.py
rmc_vasp_init_N.py
```

For example, if:

```text
rmc_init_4.py
```

exists, it is used for the RMC run with sequence number 4.

Similarly:

```text
rmc_vasp_init_5.py
```

is used for the VASP run with sequence number 5.

`N` refers to the shared RMC/DFT sequence number, not an RMC-only or DFT-only counter.

## 7. Continuing a Numbered Initialization File

Numbered initialization files contain:

```python
CONTINUE_NUMBERED_INIT = False
```

### `False`

When:

```python
CONTINUE_NUMBERED_INIT = False
```

the numbered initialization file is used only for the current run.

The next run of the same type returns to the standard initialization file.

For example:

```text
log4_rmc -> rmc_init_4.py
log5_dft
log6_rmc -> rmc_init.py
```

### `True`

When:

```python
CONTINUE_NUMBERED_INIT = True
```

the numbered initialization file continues to be used for subsequent runs of the same type.

For example:

```text
log4_rmc -> rmc_init_4.py
log5_dft
log6_rmc -> rmc_init_4.py
log7_dft
log8_rmc -> rmc_init_4.py
```

If a newer numbered initialization file appears later, that file takes precedence.

## 8. Initialization Files Are Reloaded Dynamically

Even when `rmc_init_4.py` remains active through `CONTINUE_NUMBERED_INIT=True`, the initially loaded Python module is not kept fixed in memory.

Each run reloads the file using:

```python
runpy.run_path(...)
```

Therefore, editing `rmc_init_4.py` during execution changes the settings used for the next RMC run.

The same rule applies to VASP. Add a future numbered init before its stage loads it. A stage already in progress uses the conditions it has loaded. Added or edited files take effect when the selected init is loaded next. A new numbered init takes precedence over one being reused. After restarting the process, selection begins with the standard name and switches to the file for the next number if it exists.

Archives contain the generated DAT or INCAR. The standard backup lists do not include numbered init source files, so preserve the chosen init separately when you need to reproduce the run.

## 9. RMC and VASP Initialization

On the RMC side:

```python
rmc_dat.init(...)
```

establishes the initial `*.dat` input, followed by `set_*()` calls to configure calculation conditions.

On the VASP side:

```python
vasp_incar.init()
```

establishes the initial `INCAR` input, followed by `set_tag()` calls.

Existing input files are used as the initial state when present.

The presence of an existing input file does not disable initialization.

Standard startup and manual continuation use the same alternating loop. On restart, `max_rmc_dft_loop` sets the number of loops to run independently of the log number.

## 10. Transferring Structures from RMC to VASP

After RMC completes:

```python
shutil.copy(f"{config.cfg_name}.vasp", "POSCAR")
```

copies the VASP-format structure obtained from RMC to `POSCAR` for the next VASP calculation.

## 11. Transferring Structures from VASP to RMC

VASP's `postprocess()` archives the VASP results. RMC_DFT then converts CONTCAR to the CFG used by the next RMC run.

Repeating these transfers enables alternating RMC and DFT calculations.

## 12. Choosing the Appropriate Initialization Files

For normal operation, use only:

```text
rmc_init.py
rmc_vasp_init.py
```

Add numbered files only when conditions must change at a particular run:

```text
rmc_init_N.py
rmc_vasp_init_N.py
```

For a one-time change:

```python
CONTINUE_NUMBERED_INIT = False
```

For a persistent change:

```python
CONTINUE_NUMBERED_INIT = True
```

The design principle in v0.6.13 is to keep calculation conditions and their continuation settings in initialization files, rather than embedding them in the execution logic of `rmc_vasp_script.py`.
