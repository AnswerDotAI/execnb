# Release notes

<!-- do not remove -->

## 0.4.6

### Breaking Changes

- Return captured stream and display text as strings ([#107](https://github.com/AnswerDotAI/execnb/pull/107)), thanks to [@jph00](https://github.com/jph00)


## 0.4.5

### Bug Fixes

- Preserve timeout details in CaptureShell.last_result ([#106](https://github.com/AnswerDotAI/execnb/pull/106)), thanks to [@jph00](https://github.com/jph00)


## 0.4.4

### Bug Fixes

- Clear stale notebook exceptions ([#105](https://github.com/AnswerDotAI/execnb/pull/105)), thanks to [@jph00](https://github.com/jph00)


## 0.4.3

### New Features

- Compose CaptureShell over ipycore.Shell, remove NbResult, and harden worker teardown ([#104](https://github.com/AnswerDotAI/execnb/pull/104)), thanks to [@jph00](https://github.com/jph00)


## 0.4.2

### Breaking Changes

- Build CaptureShell directly on ipycore and remove execnb.minipy and the IPython backend ([#103](https://github.com/AnswerDotAI/execnb/pull/103)), thanks to [@jph00](https://github.com/jph00)


## 0.4.1

### New Features

- Add cache_size option to CaptureShell and migrate to fastship ([#102](https://github.com/AnswerDotAI/execnb/pull/102)), thanks to [@jph00](https://github.com/jph00)
- Add minipy page, link it from README and index, and update nbdev site and sidebar config ([#101](https://github.com/AnswerDotAI/execnb/issues/101))


## 0.4.0

### Breaking changes

- Add built-in minipy shell backend, make IPython optional, and turn CaptureShell into a factory, removing profiles and SmartCompleter ([#100](https://github.com/AnswerDotAI/execnb/issues/100))


## 0.3.5

- execnb now requires Python 3.11 or later. The built-in shell does not need IPython. To require the native backend, install `execnb[ipython]` and pass `use_ipython=True`.
- For nbdev, run `pip install -U 'nbdev[exec]>=3.3.36'`. If you must keep an older nbdev, pin `execnb<0.3.5`. Older nbdev passes the removed `profile` keyword even when `exec_profile` is false.
- `CaptureShell` is now a factory, not a class you can subclass or use in `isinstance()`. Remove `profile=` and `load_profile()` calls. Put any imports or setup you need in the notebook instead of relying on IPython profile startup files.


## 0.3.4

### Bugs Squashed

- Update CLI flags for fastcore.script hyphenation ([#98](https://github.com/AnswerDotAI/execnb/pull/98)), thanks to [@jph00](https://github.com/jph00)


## 0.3.3

### New Features

- Record cell execution timing in metadata.execution using Jupyter `record_timing` keys plus a total elapsed-seconds field ([#97](https://github.com/AnswerDotAI/execnb/issues/97))


## 0.3.2

### New Features

- Run cells on a per-shell background event loop with sync API, replacing SIGALRM timeouts with per-cell timeouts and task reaping ([#96](https://github.com/AnswerDotAI/execnb/issues/96))


## 0.3.0

### New Features

- Make CaptureShell API async: run, cell, `run_all`, execute and `exec_nb` are now coroutines ([#95](https://github.com/AnswerDotAI/execnb/issues/95))


## 0.2.10

### New Features

- Add CaptureShell.`run_text` to execute code and return its outputs rendered as concise text ([#94](https://github.com/AnswerDotAI/execnb/issues/94))
- move nbopen/nbrun/`select_cells` to fastcore, and suppress IPython duplicate traceback printing ([#93](https://github.com/AnswerDotAI/execnb/issues/93))
- Add real async execution to CaptureShell: `arun_cell`, `run_async`, and `nbrun_async` now await cells on the calling loop so top-level await works ([#92](https://github.com/AnswerDotAI/execnb/issues/92))


## 0.2.9

### New Features

- Add `stop_on_error` param to `nbrun` ([#91](https://github.com/AnswerDotAI/execnb/issues/91))


## 0.2.8

### New Features

- Refactor `_is_exported`/`_is_noeval` to use cell directive API instead of regex on raw source ([#90](https://github.com/AnswerDotAI/execnb/issues/90))
- Add input cleanup to strip leading comments before cell magics and improve the resulting error message ([#89](https://github.com/AnswerDotAI/execnb/issues/89))


## 0.2.7

### New Features

- Refactor shell execution to support nested `run_cell` calls and clear stale cell outputs ([#87](https://github.com/AnswerDotAI/execnb/issues/87))

### Bugs Squashed

- Fix quiet mode to not apply trailing-semicolon suppression to cell magics ([#88](https://github.com/AnswerDotAI/execnb/issues/88))


## 0.2.6

### New Features

- nbrun: accept multiple cell ids, validate unique prefix match, and raise on missing notebook path ([#86](https://github.com/AnswerDotAI/execnb/issues/86))


## 0.2.5

### New Features

- Add `profile` support to CaptureShell to load IPython profile config, extensions, and startup files ([#85](https://github.com/AnswerDotAI/execnb/issues/85))



## 0.2.4

### New Features

- Add `skip_noeval` to skip `#| eval: false` and `nbdev_export()` cells ([#84](https://github.com/AnswerDotAI/execnb/issues/84))


## 0.2.3

### New Features

- Add `select_cells`, `nbopen`, and `nbrun` for running notebook cells by id prefix ([#83](https://github.com/AnswerDotAI/execnb/issues/83))


## 0.2.2

### New Features

- Add `mpl_format=None` param option that skips inline matplotlib setup ([#82](https://github.com/AnswerDotAI/execnb/issues/82))


## 0.2.1

### New Features

- Move nbio to fastcore ([#81](https://github.com/AnswerDotAI/execnb/issues/81))


## 0.2.0

### Breaking changes

- Move nbio to fastcore ([#81](https://github.com/AnswerDotAI/execnb/issues/81))


## 0.1.18

### Bugs Squashed

- id not extracted from cell meta ([#80](https://github.com/AnswerDotAI/execnb/issues/80))


## 0.1.17

### New Features

- Add cell id in nbio ([#79](https://github.com/AnswerDotAI/execnb/issues/79))


## 0.1.16

### Bugs Squashed

- Catch errors before exec ([#77](https://github.com/AnswerDotAI/execnb/issues/77))


## 0.1.15

### New Features

- Add --verbose flag to `exec_nb` for real-time output ([#75](https://github.com/AnswerDotAI/execnb/pull/75)), thanks to [@radekosmulski](https://github.com/radekosmulski)


## 0.1.14

### New Features

- Support for graphviz and other svg rendering in outputs ([#73](https://github.com/AnswerDotAI/execnb/pull/73)), thanks to [@curtis-allan](https://github.com/curtis-allan)


## 0.1.12

### New Features

- Allow render outputs to take in functions that can modify HTML prior to being returned ([#72](https://github.com/AnswerDotAI/execnb/pull/72)), thanks to [@Isaac-Flath](https://github.com/Isaac-Flath)
- Use fastcore `strip_ansi` instead of ipython text ([#71](https://github.com/AnswerDotAI/execnb/pull/71)), thanks to [@erikgaas](https://github.com/erikgaas)


## 0.1.11

### New Features

- Limit to param names in completions if available ([#67](https://github.com/AnswerDotAI/execnb/issues/67))


## 0.1.10

### Bugs Squashed

- `execution_count` and traceback formatted incorrectly ([#66](https://github.com/AnswerDotAI/execnb/issues/66))


## 0.1.9

### New Features

- add `shell.run_async` ([#63](https://github.com/AnswerDotAI/execnb/pull/63)), thanks to [@comhar](https://github.com/comhar)
- Use pygments for md output rendering ([#62](https://github.com/AnswerDotAI/execnb/issues/62))
- Add optional image rendering control to `render_outputs` ([#61](https://github.com/AnswerDotAI/execnb/pull/61)), thanks to [@ncoop57](https://github.com/ncoop57)
- Add option to use ansi2html renderer ([#57](https://github.com/AnswerDotAI/execnb/pull/57)), thanks to [@Isaac-Flath](https://github.com/Isaac-Flath)

### Bugs Squashed

- Missing execution count in run cells ([#65](https://github.com/AnswerDotAI/execnb/issues/65))
- Fix matplotlib rendering in `render_outputs` ([#64](https://github.com/AnswerDotAI/execnb/pull/64)), thanks to [@johnowhitaker](https://github.com/johnowhitaker)


## 0.1.8

### New Features

- Add support for timeouts in CaptureShell ([#60](https://github.com/fastai/execnb/issues/60))
- Add `render_outputs` ([#55](https://github.com/fastai/execnb/issues/55))
- Add SmartCompleter ([#54](https://github.com/fastai/execnb/issues/54))
- Major refactor of CaptureShell ([#53](https://github.com/fastai/execnb/issues/53))
- add markdown to doc output ([#52](https://github.com/fastai/execnb/issues/52))

### Bugs Squashed

- Use `callable` instead of `Callable` ([#59](https://github.com/fastai/execnb/issues/59))


## 0.1.6

- New functions for extracting outputs


## 0.1.5

### New Features

- Add `DummyHistory` ([#38](https://github.com/fastai/execnb/issues/38))

### Bugs Squashed

- `CaptureShell.enable_matplotlib` does not follow its parent's interface ([#42](https://github.com/fastai/execnb/issues/42))
- Specify encoding when reading file in `write_nb` ([#41](https://github.com/fastai/execnb/pull/41)), thanks to [@RalfG](https://github.com/RalfG)


## 0.1.4


### Bugs Squashed

- `CaptureShell.shell` sets `cell.outputs` to ordinary dicts instead of `AttrDict`s ([#39](https://github.com/fastai/execnb/pull/39)), thanks to [@seeM](https://github.com/seeM)


## 0.1.3

### New Features

- Add `DummyHistory` ([#38](https://github.com/fastai/execnb/issues/38))

### Bugs Squashed

- `nbdev_test` fails due to unescaped backslash in windows path ([#37](https://github.com/fastai/execnb/issues/37))


## 0.1.2

### New Features

- Only write file if changed in `write_nb` ([#35](https://github.com/fastai/execnb/issues/35))
- faster startup with `MPLBACKEND` environment variable to lazily set matplotlib backend ([#33](https://github.com/fastai/execnb/pull/33)), thanks to [@seeM](https://github.com/seeM)


## 0.1.1

### New Features

- Support `ipywidgets` ([#24](https://github.com/fastai/execnb/issues/24))

### Bugs Squashed

- Seaborn is not compatible with execnb ([#27](https://github.com/fastai/execnb/issues/27))


## 0.1.0

### New Features

- Remove usage of fastcore.xtras and fastcore.foundation to reduce chance of macOS fork issue ([#26](https://github.com/fastai/execnb/issues/26))


## 0.0.10

### New Features

- add `mk_cell` ([#25](https://github.com/fastai/execnb/issues/25))
- Add new nb function ([#23](https://github.com/fastai/execnb/pull/23)), thanks to [@dleen](https://github.com/dleen)
- Parameterize Notebooks ([#19](https://github.com/fastai/execnb/issues/19))
  - (This was completed earlier but not marked done in gh issues)


## 0.0.9

### New Features

- use fork mode on mac ([#22](https://github.com/fastai/execnb/issues/22))


## 0.0.8

- Use nbdev2


## 0.0.6

### Bugs Squashed

- do not fail if matplotlib is not installed when running  `%matplotlib inline` ([#6](https://github.com/fastai/execnb/pull/6)), thanks to [@hamelsmu](https://github.com/hamelsmu)


## 0.0.3

- Add notebook dir to python path


## 0.0.2

- Compat with nbdev test runner


## 0.0.1

- Initial release
