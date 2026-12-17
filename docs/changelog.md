# Changelog

This file records the main changes made to the project.

## [Unreleased]

Last updated: 2026-12-17

### Single-axis piezo stage interface (objective focus piezo, PALM PIFOC)

#### Changed

- `interface/single_axis_piezo_stage_interface.py` rewritten (2026-12-17): `SingleAxisPiezoStage(Base)` for
  single-axis piezo stages such as an objective focus piezo (PI PIFOC of the PALM microscope). Separate from the
  multi-axis stage interface on purpose (focus logic instead of ROI logic, one axis: positions are floats, not
  dictionaries of axes). Licence header in the style of the other interfaces.
  - Conventions (class docstring): µm for every position and step; blocking moves (return once the target is
    reached, with the new position); out-of-range requests refused with ValueError before any move; hardware
    errors raised, not only logged; the controller axis name stays inside the driver.
  - Abstract methods: `get_constraints()` (always 'unit': 'um', 'pos_min', 'pos_max', 'max_step'; drivers may
    add keys), `get_pos()`, `move_abs(target_pos)`, `move_rel(step)`; each with parameters, return value and
    exceptions documented. `is_moving` of the draft removed (blocking moves); unused typing imports removed.
  - The PIFOC driver (`hardware/single_axis_piezo_stage/PI_pifoc.py`) is not changed yet and does not follow
    the interface (returns error flags instead of positions, logs instead of raising, extra `get_status`).

### Hi-M SD: ZEN autofocus images sent to the server with the acquisitions

#### Changed

- `HiMSDTask` (transfer_data on): the ZEN autofocus images (`*_AcquisitionBlock1_pt*.czi`,
  `autofocus_check.AUTOFOCUS_IMAGE_PATTERN`) are copied to the server too, with the same rules as the acquisitions
  (`*_AcquisitionBlock2_pt*.czi`): same moments (start of each fluidics step; cleanup after a normal end only, not
  after an interrupt, an error or an autofocus stop), same destination (`<save_network_path>/<ZEN folder name>/`,
  path relative to the ZEN folder kept), only the images of the ROIs already imaged.
  - `_TRANSFER_PATTERN` replaced by `_TRANSFER_PATTERNS`: (pattern, counter, what is counted) pairs -
    acquisitions <- `_acquisitions_done`, autofocus images <- `_af_checks_done` (new counter, incremented in
    `_check_autofocus` once ZEN has finished writing the image, whatever the score). For each pattern the files
    are sorted by pt number and only the first <counter> are queued, so the image ZEN creates in advance for the
    next ROI is never sent.
  - One info line per pattern ("Data transfer: <found> file(s) (<pattern>) in <ZEN folder>, <n> newly queued,
    ...") and one "no ZEN file matches <pattern>" warning per pattern when files were expected; the
    "run not completed" line says "ZEN images". Class docstring and comments updated.
- Tests (tests/test_him.py): `transfer` block - 3 ROIs imaged, 4 Block1 + 4 Block2 files: the 3 first of each in
  pt order queued (mocked transfer helper); cleanup: normal end queues and flushes both kinds, interrupt and
  autofocus stop queue none; queue checks and warnings per pattern. `sd_zen_folder` block: the fake SD run with
  transfer_data now finds the N autofocus images on the server (identical copies); log check of the 2-cycle run
  updated to the new wording.

### Fluidics timing: needle rinsing time in the injections file, estimated injection times

#### Added

- Needle rinsing time (injections configurator logic `logic/injections_configurator_logic.py`):
  - module constants `DEFAULT_NEEDLE_RINSING_TIME_S = 30`, `NEEDLE_RINSING_TIME_RANGE_S = (0, 600)` (also
    attributes of `InjectionsLogic`, read by the GUI);
  - property `needle_rinsing_time` (int, s), `set_needle_rinsing_time(value)` (refuses a value that is not a
    whole number of seconds within 0..600: error logged, value unchanged), signal `sigRinsingTimeChanged(int)`
    (emitted when the value changes and by `load_injections`);
  - `save_injections` writes the top-level key `needle_rinsing_time`; `load_injections` reads it (missing in
    older files: default 30 s and an info line; invalid value: error and default).
- Injections GUI (`gui/injections_setup/injections_gui.py`): `rinsing_time_spinBox` 0..600, suffix " s",
  tooltip "Needle rinsing after each Hi-M cycle (0 = no rinse)", connected to `set_needle_rinsing_time`, updated
  from `sigRinsingTimeChanged` (signals blocked).
- Hi-M task (`HiMTaskBase`, all setups): needle rinse after each cycle from `needle_rinsing_time` of the
  injections file (read with the injections file, `_needle_rinsing_time_of`); files without the key use the task
  option `needle_rinsing_duration_s` (default 30, unchanged). The value and its source are logged (info line).
  A value that is not a number within 0..600 s is reported with the other problems, before any hardware call.
  `_rinse_needle` uses this value; 0 skips the rinse ("Needle rinse skipped (needle_rinsing_time = 0)"), the SD
  subclass still pauses the transfer after it. HiM_parameters.yml, '2- fluidic parameters':
  `needle rinsing time (s)`. Class docstring updated.
- Estimated injection times:
  - pure functions (module level, no Qt): `estimate_sequence_time(steps)` (injection step: volume / flowrate *
    60; incubation step: its time; steps with a missing or zero volume / flowrate or a missing incubation time
    count as 0), `ignored_sequence_steps(steps)` (numbers of those steps), `experiment_time_estimates(...)`
    (hybridization, photobleaching, rinse, per-cycle total, number of probes, experiment total, ignored steps);
    steps given as sequence model items or as injections file entries;
  - logic: `time_estimates()` and signal `sigTimeEstimatesChanged`, emitted when a list, the probes or the
    rinsing time change and after `load_injections`;
  - GUI: read-only `hybridization_time_lineEdit`, `photobleaching_time_lineEdit`, `injection_time_lineEdit`
    (per cycle: hybridization + photobleaching + rinse), seconds rounded to the second, updated on every change;
    tooltip of the per-cycle value: whole experiment (<n> probes) in s and h / min, minimum-time note (valve
    switching, needle moves and the flow regulation ramp not included); '*' and the ignored steps in the tooltip
    when a step has no volume or flowrate.
- Estimated times shown in minutes (one decimal, e.g. "8.0 min", '*' kept for ignored steps); tooltip of the
  per-cycle value: per-cycle total in minutes, whole experiment in hours and minutes ("1 h 12 min"). The logic
  still computes in seconds; display helpers `format_minutes` / `format_hours_minutes` (module level, no Qt);
  rinsing time spin box unchanged (seconds); .ui labels "(min)" (Qt Designer).
- `ui_injection_setup.ui` (Qt Designer): `rinsing_time_spinBox`, `rinsing_time_label`,
  `hybridization_time_lineEdit`, `photobleaching_time_lineEdit`, `injection_time_lineEdit` and the labels
  `hybridization_time_label`, `label_12`, `label_13`. Range, suffix and tooltips are set in the GUI code (the
  .ui spin box range 0..200 is replaced at activation).
- Test data: `needle_rinsing_time: 1` in tests/data/him_injections.yml. No Hi-M injections file in
  custom_config/custom_experiments_config/*/ outside yet_to_be_used/ (dummy/fluidics_test_injections.yml is the
  fluidics task example): no example file changed.
- Tests:
  - tests/test_fluidics.py, new block "injections configurator: needle rinsing time and time estimates":
    estimate functions (480 s, 600 s, ignored step reported, per-cycle and experiment totals with 3 probes),
    logic (default, refused values, signal, save / load, file without the key, estimates after load), GUI
    (spin box, read-only line edits, update after adding steps / changing the rinse / load / delete, '*').
  - tests/test_him.py, cycles block: the rinse uses the file value (1 s) and not the option (5 s), info line,
    HiM_parameters.yml value; file without the key -> option; 0 -> no start_rinsing call; 601, -1 and a
    text -> error before any hardware call.

### Imaging modality recorded for the Hi-M and ROI scan experiments

Information only (no task changes its behaviour): the imaging modality of each experiment that saves images is
chosen in the experiment configurator and written in the experiment file, the parameter file and metadata.yml.
Key: `imaging_modality` (key of the Acquisition section of Spinning_Disk_setup.cfg).

#### Added

- Configurator logic (`logic/experiment_configurator_logic.py`):
  - module constant `IMAGING_MODALITIES = ('epifluorescence/widefield', 'brightfield', 'confocal',
    'spinning_disk', 'TIRF', 'light_sheet')`, shared by all instruments (also `ExpConfigLogic.IMAGING_MODALITIES`,
    read by the GUI);
  - option `default imaging modality` (default: the first item); an invalid value gives a warning at activation
    and the first item is used; documented in the module docstring;
  - field `imaging_modality`: `update_imaging_modality(value)` refuses a value not in the list (warning, value
    kept). A new experiment whose definition declares the field starts with the option of the setup: the
    default written in the definition is replaced by it in `_get_definition_defaults`, so the option is the only
    source of the default. Loading a file without the key gives the default (no error); an unknown value gives
    a warning and the default.
- Configurator GUI (`gui/experiments_setup/exp_configurator_gui.py`): `imaging_modality_comboBox` filled with
  `IMAGING_MODALITIES` (in order), default of the setup selected; field `imaging_modality` -> `imaging_label` +
  `imaging_modality_comboBox` in the general section, shown only for the definitions that declare it (hidden by
  default in `set_visibility_general_settings`); connected to `update_imaging_modality`; `update_entries`
  selects the value of the configuration; signals blocked during refreshes.
- `ui_exp_configurator.ui`: widgets `imaging_label` and `imaging_modality_comboBox` (row 4 of the general block,
  added with Qt Designer).
- Experiment definitions: field `imaging_modality` (required, default "epifluorescence/widefield") after the
  sample fields in spinning_disk/him_epi.yaml, spinning_disk/roi_multicolour_scan.yaml, ramm/him.yaml,
  ramm/roi_multicolour_scan.yaml, palm/roi_multicolour_scan.yaml, dummy/him.yaml,
  dummy/roi_multicolour_scan.yaml. Not in the confocal SD definitions, the OPM definition and yet_to_be_used/.
- `OPM_config.cfg`, experiments_configurator_logic: `default imaging modality: 'light_sheet'` (no effect yet: the
  only OPM definition, psf_stack.yaml, does not declare imaging_modality). RAMM_config.cfg does not configure
  the configurator logic; the other configurations use the default (epifluorescence/widefield).
- Metadata templates: `- imaging_modality:` after `sample_name` in the Acquisition section of
  Spinning_Disk_setup.cfg (added by hand), RAMM_setup.cfg, OPM_setup.cfg and PALM_setup.cfg.
- `tasks/common/run_metadata.fill_run_metadata`: parameter `imaging_modality=None`, written in the Acquisition
  field when given (left empty otherwise, e.g. callers that do not pass it). The Hi-M task (`HiMTaskBase`,
  all setups) and the ROI scan task (`RoiScanTaskBase`, all setups) pass the value of the experiment file.
  HiM_parameters.yml and parameters.yml already hold every key of the experiment file, imaging_modality
  included (checked by the tests).
- Tests:
  - tests/test_logic_helpers.py, new section "configurator: imaging modality": list, option (default, TIRF,
    invalid -> warning and first item), new experiment, update refused, load without the key / with TIRF / with
    an unknown value, save; GUI combo box (six values in order, shown only for a definition that declares the
    field, combo -> logic, loaded value selected); definitions, OPM option and templates of the repository.
  - tests/test_roi_scan.py, section "run folder and run files": `fill_run_metadata` with / without the value;
    ROI scan dummy: imaging_modality in metadata.yml (Acquisition) and in parameters.yml.
  - tests/test_him.py, block `metadata`: Hi-M dummy imaging_modality in metadata.yml (Acquisition) and in
    HiM_parameters.yml; without it, the Acquisition field stays empty.

### Dummy setup: field of cells for the dummy camera, sample file on the dummy experiments

#### Changed

- Dummy camera (`hardware/camera/dummy_camera.py`, 2026-11-16): `CameraDummy._create_scene(height, width)` now
  builds a field of fixed cells instead of the gradient, the three blobs and the bright top-left marker. Each
  cell: an ellipse with a faint cytoplasm (soft edge), an off-centre nucleus with a chromatin-like texture
  (smoothed noise, `scipy.ndimage.gaussian_filter`) and, in ~70 % of the cells, one to three bright foci.
  - The cells are placed at a fixed density (dart throwing with a grid lookup, new `_cell_centres`), so their
    number grows with the sensor size: 14 at 512 x 512, 28 at 1024 x 1024, 88 at 3200 x 3200.
  - Module constants: `REFERENCE_SIZE = 512`, `CELL_RADIUS_PX = 44` (mean semi-axis on a 512 px sensor),
    `CELL_SIZE_EXPONENT = 0.5` (cell size ~ (sensor size / 512) ** exponent; 0: fixed size in px),
    `CELL_SPACING = 2.0` (minimum distance between centres, in mean radii).
  - Background 100, float32 output; fixed seed (`SCENE_SEED = 7`, optional `seed` argument), so the image is
    the same at every start for a given sensor size. Built once at activation (~0.1 s at 1024 x 1024,
    ~0.7 s at 3200 x 3200).
  - `_create_frame` unchanged (ROI crop, exposure / gain scaling, gaussian noise, clip to uint16). Module and
    method docstrings updated.

#### Added

- Dummy experiment definitions `dummy/him.yaml` and `dummy/roi_multicolour_scan.yaml`: field `sample_file`
  (optional, empty by default, so a quick test runs without a sample file; required on the SD). sample_tag of
  the ROI scan kept.
- `dummy_config.cfg`, options of experiments_configurator_logic: `default sample path`
  (/home/jb/qudi/qudi_sample_preparation/) and `sample template` (sample_template.yml of the repository).
- `HiMDummyTask` and `RoiScanDummyTask` needed no change: the sample file is read and written by the shared base
  classes (`HiMTaskBase` / `RoiScanTaskBase`): experiment_parameters/sample.yml (exact copy) and the Sample
  section of metadata.yml when sample_file is set, nothing without it.
- Tests:
  - tests/test_roi_scan.py, new section "dummy camera": scene size, float32, background, no saturated top-left
    block, same image for two cameras of the same size, at least twice as many cells at 1024 x 1024 as at
    512 x 512, frames within 0..65535 (also clipped at high exposure / gain), camera ROI crop, scene
    creation at 3200 x 3200 under 3 s.
  - tests/test_roi_scan.py, section "run folder and run files" (5b): ROI scan dummy with a sample file
    (sample.yml and Sample section); dummy definition field sample_file.
  - tests/test_him.py, block `metadata`: Hi-M dummy sample.yml is an exact copy and the Sample section holds
    the file values; a run without sample_file is unchanged (no sample.yml, no Sample section); dummy
    him.yaml field and configurator sample options of dummy_config.cfg.
  - No existing test relied on the former gradient, blobs or marker.
  - Checks of the Sample section adapted to the metadata template, which now has its own (empty) Sample
    section after Time: with a sample file the values fill that section in its place, without one it stays
    empty (appended / absent as before for a template without it). Affected: Hi-M run files and Hi-M SD sample
    file, ROI scan 5b SD and 5b dummy (sample_file empty / absent); these failed on main since the template change.

### Hi-M SD: autofocus stop reported as a controlled stop

#### Fixed

- When the autofocus check stopped a Hi-M SD run (minimum fraction of passed ROIs no longer reachable),
  `HiMSDTask._autofocus_failed` raised RuntimeError: the cleanup ran, but qudi-core logged "Exception during
  main run method" with a traceback at error level, as for a crash (2026-11-06).
  - New `HiMRunStopped(reason, source)` (module level in him.py): expected stop decided by the task.
    `_autofocus_failed` raises it (abort flag kept for the cleanup; the error line before the raise removed, the
    warning of the failed ROI kept) and stores the details for the pop-up (cycle, RT, failed ROIs with their
    score, threshold, reachable / minimum fractions).
  - `HiMTaskBase._run` catches it around the cycle loop: one info line "Hi-M experiment stopped by the autofocus
    check: <reason>" (no traceback) and a normal return with the keys of the normal result plus
    `completed: False, stopped: True, reason`. `_run_completed` stays False. Any other exception unchanged.
  - Last log line: "Hi-M task ended after <n>/<total> cycle(s) - stopped by the autofocus check".
  - At the very end of the cleanup (after the hardware reset, autofocus report, transfers and log): information
    pop-up "Hi-M experiment stopped by the autofocus check" with the failed ROI(s) and score(s), the threshold, the
    fractions, the cycles completed and the local metadata folder; an error while showing it is a warning.
  - `popups.show_info_popup(title, text)`: non-modal information box created in the GUI thread (same mechanism
    as `show_warning_popup`, which already does not block the task thread: queued signal, box kept referenced
    until it is closed).
  - Tests (tests/test_him.py, pop-up mocked): stop without exception / error line, single info line, result,
    cleanup and report done, pop-up once after the cleanup with its text; no pop-up for a normal end or an
    interrupt; another exception (hardware error) still raised.

### Hi-M SD: fluidics record and live copy of the metadata

#### Added

- Fluidics record (2026-11-06): `<metadata folder>/fluidics/fluidics_log.csv` (`HiMSDTask.FLUIDICS_SUBFOLDER` /
  `FLUIDICS_LOG_NAME`), header at creation, one row appended per sampling interval of the flow logic during
  every injection and needle rinse: time (ISO, local, s), elapsed_s, RT, step ('hybridization 2/4',
  'photobleaching 1/2', 'rinse'), buffer (the probe of the cycle for a probe injection),
  flowrate_setpoint_ul_min, pressure_setpoint, flowrate_ul_min, pressure (pressure columns with the unit of the
  flow logic), volume_ul. Values read in the task thread from what the flow logic keeps (total_volume,
  latest_flowrate, latest_pressure, pressure_setpoint; setpoint of the step), no Qt signal. A write error: one
  warning, no more record for the run.
  - `FluidicsStepsMixin`: optional hooks `_on_fluidics_sample(step_info, values)` (each poll of the injection wait)
    and `_on_fluidics_step_done(step_info)` (end of each injection), no-op by default; `_fluidics_values()`.
    `HiMTaskBase._rinse_needle` calls the same hooks (its poll is unchanged). The injection wait polls every
    `volume_poll_interval_s` (1 s), not at the flow logic's `sampling_interval`: `HiMSDTask` uses
    `min(volume_poll_interval_s, sampling_interval)` (1 s on the SD, unchanged); the rinse wait polls every 0.1 s
    and rows are written once per sampling interval. Other setups unchanged.
- Live copy of the metadata to the server with transfer_data on (2026-11-06): a second DataTransfer
  (`_metadata_transfer`, same server folder, always allowed) copies the metadata files to
  `<save_network_path>/<ZEN folder name>/metadata/` right after qudi updates them (`_sync_metadata`): run files
  (metadata.yml, experiment_parameters/, initial autofocus_reference.npy, empty score and fluidics files), after
  each ROI (score file, movie_name.txt, log), at the end of each injection / rinse (fluidics record, log), at the
  end of each cycle (reference_images_<RT>.npy once, log). autofocus_reference.npy is copied at the start and in
  the cleanup only. Cleanup: pending live copies sent and that thread stopped (the two threads never write the
  same server file), then the full copy with update=True, log last. transfer_data off: unchanged.
  - `DataTransfer.add(src, relative_dest, update=False)`: with update=True a file already sent is queued again
    when its size or modification time changed since its copy started (no duplicate in the queue), and copied
    even when the server file has the same size.
- Tests (tests/test_him.py): fluidics record (columns, rows per step, buffer, write error, nothing for the dummy
  setup), add(update=True), live copy during the run (after the first ROI, while the image copies are paused;
  autofocus_reference.npy at the start and the end only; reference_images_<RT>.npy once per cycle; final
  versions on the server), nothing on the server before the cleanup with transfer_data off.

### Run files: experiment_parameters/ subfolder

#### Changed

- Parameter files of a run grouped in `<metadata folder>/experiment_parameters/`
  (`run_metadata.EXPERIMENT_PARAMETERS_SUBFOLDER`, `experiment_parameters_folder()`), created right after the
  metadata / run folder (2026-11-05):
  - Hi-M (all setups): HiM_parameters.yml, injections.yml, sample.yml. injections.yml is now copied by
    `HiMTaskBase` (all setups; the spinning-disk task did it before).
  - ROI multicolour scan (all setups): parameters.yml, sample.yml.
  - Unchanged at the top of the metadata folder: metadata.yml, movie_name.txt, HiM_task.log; autofocus/ unchanged.
  - `sample_info.add_sample_to_run(folder, ...)`: the tasks pass the subfolder (sample.yml there, metadata.yml
    at the top); log message with the path of the injections copy.
  - `autofocus_report`: HiM_parameters.yml read from `<metadata>/experiment_parameters/` when it exists, otherwise
    from the metadata folder (older runs, legacy qudi-HiM); `summarize_folder` finds the runs of every layout (new
    `parameters_file()`).
  - Server copy of the metadata (Hi-M cleanup transfer, ROI scan `copy_metadata_to_server`): recursive, the
    subfolder is copied (tested).
  - Comments updated: SD experiment definitions (sample_file), sample_template.yml.
  - Tests: tests/test_him.py, tests/test_roi_scan.py, tests/test_logic_helpers.py (paths, folder tree, report
    layouts, server copy).

### Hi-M SD online transfer: acquisitions never sent

#### Fixed

- No ZEN acquisition copied to the server during a Hi-M SD run with transfer_data on; the server folder
  `<save_network_path>/<ZEN folder name>/` only appeared at the end, with the metadata (2026-11-05).
  - Cause: `HiMSDTask._TRANSFER_PATTERN` was `*_AcquisitionBlock3_pt*.czi`, but the ZEN acquisitions are
    `*_AcquisitionBlock2_pt*.czi` (autofocus images: `*_AcquisitionBlock1_pt*.czi`); nothing matched, nothing was
    queued and nothing was logged. The tests' fake ZEN wrote Block3 files too, so they did not see it.
  - Pattern `*_AcquisitionBlock2_pt*.czi` (docstrings, tests and the two transfer lines of this devlog corrected).
  - Only the acquisitions of the ROIs already imaged are queued: `HiMSDTask._acquisitions_done` is incremented
    when `_image_roi` returns; `_queue_acquisitions` sorts the matching files by pt number
    (`autofocus_check.sort_czi_paths`) and queues the first N (start of each fluidics step and cleanup).
  - Each listing logged: "Data transfer: <found> acquisition file(s) (<pattern>) in <ZEN folder>, <new> newly
    queued, <pending> waiting, <sent> sent"; a warning when acquisitions were done but no file matches the
    pattern ("... check the ZEN block numbers").
  - The server folder is created as soon as the ZEN folder is known (`_create_data_folder`), by the transfer
    thread (new `DataTransfer.make_dir(relative_dir)`: no wait, no exception; a failure marks the server as
    down). `DataTransfer`: new read-only `pending_count` / `sent_count`; `add` returns True when the file was
    queued.
  - Tests (tests/test_him.py): queueing (Block2 only, first N in pt order, warning), make_dir, and a 2-cycle SD run
    (server folder before the first fluidics step, cycle 1 files on the server at the start of the imaging of
    cycle 2).

### Run files: autofocus subfolder, one score CSV, no experiment copy

#### Changed

- Autofocus files of the Hi-M SD task in `<metadata folder>/autofocus/` (2026-11-05):
  `autofocus_check.AUTOFOCUS_SUBFOLDER = 'autofocus'`, created with the metadata folder; autofocus_reference.npy,
  reference_images_<RT>.npy, correlation.npy, the score CSV, autofocus_correlation_heatmap.png and
  autofocus_drift.png go there. The server copy (cleanup transfer and copy_metadata_to_server) is recursive and
  includes the subfolder.
- One score CSV written as the run goes (Hi-M SD): `ROI_probe_autofocus_summary.csv` replaces
  autofocus_scores.csv (header at creation, one row per check, also after an abort), columns
  `experiment_folder, roi_name, probe_name, correlation, cycle, shift_y_px, shift_x_px, passed`
  (`autofocus_check.SCORES_COLUMNS`; experiment_folder = ZEN folder name, probe_name = RT, correlation empty when
  the image could not be read).
- `qudi.util.autofocus_report`: autofocus files read from / report written to `<metadata>/autofocus/` when it
  exists, otherwise the metadata folder (previous qudi-core and legacy runs); HiM_parameters.yml still read from
  the metadata folder. Current runs: probe labels and drift from the task's CSV, no second CSV written; previous
  runs (autofocus_scores.csv) and legacy runs: as before (ROI_probe_autofocus_summary.csv written).
  `summarize_folder` finds both layouts. New `autofocus_folder(metadata_folder)`.
- `qudi.util.autofocus_calibration`: output CSV with the same columns (experiment_folder = name of the --images
  folder, probe_name empty); default output name autofocus_calibration_scores.csv.
- experiment_config.yaml no longer written (Hi-M and ROI scan, all setups): HiM_parameters.yml
  '1- global parameters' holds every key of the experiment file (it already did: the whole file content was
  written; the order is now explicit: _EXPERIMENT_KEYS first, then the other keys in file order); the ROI scan
  parameters.yml gets every key under 'experiment parameters' (written without key sorting). `copy_experiment_file`
  is kept in run_metadata.py but no task calls it any more (the OPM PSF stack task writes its own
  experiment_config.yaml, unchanged).
- Tests updated / added in tests/test_him.py, tests/test_roi_scan.py and tests/test_logic_helpers.py.
- tests/test_roi_path.py, ROI GUI close test: `RoiGUI.on_deactivate()` is called directly instead of deactivating
  the ROI logic / GUI modules, which saved their status variables (the test ROI list) in qudi's appdata folder
  (status-RoiLogic_logic_roi_logic.cfg), restored by the next activation of a module named roi_logic (other test
  suites, and qudi itself on the same computer).

### ROI GUI: error when closing qudi

#### Fixed

- Closing qudi raised `AttributeError: 'NoneType' object has no attribute 'tracking'` in
  `RoiGUI.close_function` (called by the closeEvent of RoiMainWindowCE) (2026-11-05). On quit qudi deactivates
  the modules, then closes the remaining windows (QApplication.closeAllWindows); `RoiGUI.on_deactivate` did not
  close its window, so it was closed after the ROI logic was gone. `on_deactivate` now closes the window (as the
  other GUI modules), and `close_function` returns without doing anything when the ROI logic is None or cannot
  be read (AttributeError / ReferenceError). Tests: tests/test_roi_path.py (optimize path section).

### Hi-M SD autofocus check: crash of the .czi reader

#### Fixed

- Native crash of the .czi reader no longer kills qudi (2026-11-05).
  - Problem: during a Hi-M SD run, qudi died with "double free or corruption (out) / Fatal Python error:
    Aborted" on the second ROI, in HiMSDTask._check_autofocus -> autofocus_score -> preprocess, right after the
    new autofocus .czi was read; no Python exception, no cleanup. Intermittent: the same files replay fine
    outside qudi.
  - Cause (most likely, not reproduced): native memory corruption in the old compiled .czi decoding stack
    (czifile 2019.7.2.2 + imagecodecs-lite 2019.12.3, built for numpy 1.x, running with numpy 2.2.5), which
    decodes the sub-blocks in several threads by default; the file was read about 10 ms after ZEN's "done"
    signal, through a network mount, possibly before ZEN finished writing it. The corruption shows up later
    (in preprocess), where the freed memory is used.
  - `autofocus_check.read_autofocus_image`: one decoding thread - `CziFile(path).asarray(max_workers=1)`
    (czifile 2019; `maxworkers=1` for recent versions), `imread(path, max_workers=1)` without the class; copy of
    the first plane. New `single_thread_read_form()`, `reader_versions()` (czifile, imagecodecs or
    imagecodecs-lite, numpy) and `read_and_score(path, ref)` (read + score; numpy / scipy / czifile only).
  - `HiMSDTask`: after the new image is found, wait until its size is non-zero and stable on two checks
    `FILE_STABLE_PERIOD_S` (0.5 s) apart (no timeout, interruptible, warning every 60 s). The image is read and
    scored in a helper process (ProcessPoolExecutor, one 'spawn' process, created in `_setup`, shut down in
    `_cleanup`; the main script of the parent is not re-imported in the child), waited for at most
    `AUTOFOCUS_JOB_TIMEOUT_S` (120 s) with interrupt checks. Exception inside the job: same retry rule as before
    (5 attempts, 1 s apart). Helper process died or timed out: error, new process, one more try; a second
    failure counts the ROI as a failed check (reference kept, empty score / passed False in
    autofocus_scores.csv, NaN in correlation.npy) and the minimum-fraction rule decides. Reader versions and
    read form logged at the start. Worker function chosen through `HiMSDTask._af_worker` (tests).
  - `qudi.util.autofocus_calibration`: same single-thread read (in its own process), reader versions printed
    at the start.
  - The reference .czi images (when there is no autofocus_reference.npy) are still read in the task process,
    once, before any hardware call (single-thread read).
  - Tests (tests/test_him.py, autofocus block, about 17 s; each crash / timeout case starts new helper
    processes): both czifile API forms with max_workers=1, stable size, helper score = in-process score, crash
    once / twice, timeout, interrupt; helper-process stand-ins in tests/_short.py; one pool shared by the suite.

### Sample template

#### Changed

- sample_template.yml (2026-11-05): organism choices B.subtilis, E.coli, M.xanthus added; fixation choice
  Live added; nuclear_stain moved right before the dyes (after library_labelling).

### Sample tag, photobleaching imaging flag, metadata copy to the server

#### Changed

- Sample tag: letters and digits only (2026-11-05). `SAMPLE_TAG_PATTERN = r'^[A-Za-z0-9]+$'` in the
  configurator logic and in `roi_multicolour_scan.py` ('-' no longer accepted, e.g. "IF-2" is rejected);
  messages, comments and the comments of the roi_multicolour_scan definitions updated; a test checks that the
  two patterns are equal.
- Metadata copied to the server when save_network_path is set (2026-11-05). The metadata are still written
  locally first.
  - `common/data_transfer.py`: `copy_metadata_to_server(log, local_metadata_dir, server_root, relative_dir,
    timeout_s, exclude=())` - every file of the folder (recursive, except the names in exclude) to
    `<server_root>/<relative_dir>/...` with a DataTransfer of its own, flush (at most timeout_s), thread stopped;
    info with the number of files sent or a warning with the number not sent and the local folder; returns the
    files not sent, never raises.
  - `RoiScanSDTask`: with save_network_path, the destination `<save_network_path>/<ZEN folder name>/metadata`
    is logged once the ZEN folder is known (no write test, no pop-up); `_cleanup` runs the cleanup of all setups
    (hardware restore) and then, in all cases (normal end, interrupt, error) and only if the local metadata
    folder exists, `copy_metadata_to_server` (`METADATA_COPY_TIMEOUT_S = 60`), in try/except.
  - `HiMSDTask`: the metadata folder (then HiM_task.log, sent after its handler is closed) is copied whenever
    save_network_path is set, with or without transfer_data; transfer_data now only controls the transfer of
    the ZEN acquisition images during the fluidics steps. Same cleanup order (autofocus report first); without
    transfer_data the DataTransfer is created only in the cleanup, for the metadata. Destination logged once
    the ZEN folder is known.

#### Added

- Configurator field `photobleaching_imaging` (bool, check box `photobleaching_imaging_checkBox`, section
  "documents" next to the injections file, hidden unless the definition declares it), logic
  `update_photobleaching_imaging(state)`; declared (optional, default false) in spinning_disk/him_epi.yaml and
  him_confocal.yaml. `HiMTaskBase` reads it (default False); True only gives the warning
  "photobleaching_imaging is not implemented yet - ignored" at the start of the run (2026-11-05).
- Tests: tag pattern cases and pattern equality, photobleaching_imaging in the configurator section of
  tests/test_logic_helpers.py; copy_metadata_to_server (transfer block), photobleaching_imaging warning and the
  metadata / log on the server without transfer_data (sd_zen_folder block) in tests/test_him.py; metadata on the
  server after a normal end and an interrupt, server down, no copy without save_network_path in the run-folder
  section of tests/test_roi_scan.py.

### Sample file

#### Added

- Sample file: one small YAML file per biological sample, attached to every Hi-M and ROI multicolour scan
  run (2026-11-05).
  - `custom_config/custom_metadata_templates/sample_template.yml`: the fields of the sample file (type
    text | choice | number, choices, min / max, required), in dialog order; fields can be added, removed or
    reordered without code change.
  - `src/qudi/tasks/common/sample_info.py` (no Qt): `load_sample_template` (ValueError for an unknown type,
    choices that are not a list, min > max, an unknown key), `load_sample_file` (RuntimeError if missing or not
    a mapping), `save_sample_file` (order kept, UTF-8, unicode), `missing_required`, `read_sample` /
    `optional_sample` (read once before the run, bytes kept) and `add_sample_to_run(folder, sample, metadata)`
    (`sample.yml` + 'Sample' section). Values of fields not in the template are kept.
  - Configurator logic: options `default sample path` (`default_sample_path`) and `sample template`
    (`sample_template_path`), both default ''; field `sample_file` with `update_sample_file(path)`.
  - Configurator GUI: `sample_prep_label` / `sample_prep_lineEdit` / `sample_prep_load_pushButton` /
    `sample_prep_edit_pushButton` (Qt Designer) mapped to `sample_file`, shown only when the definition declares
    it; Load: file dialog (*.yml) starting in the folder of the field, else `default sample path`, else home;
    Edit: `src/qudi/gui/experiments_setup/sample_dialog.py` (`SampleDialog`, QFormLayout generated from the
    template: QLineEdit / editable QComboBox with an empty first entry / QDoubleSpinBox whose empty state is
    one step below the minimum, shown as '-'; '*' on required fields; Save (disabled for a new sample),
    Save as... ('.yml' added), Cancel; saving refused while a required field is empty). Without a valid
    template, Edit shows a warning and the dialog does not open.
  - Experiment definitions (SD only): `sample_file` (required, default "") in spinning_disk/him_epi.yaml,
    him_confocal.yaml and roi_multicolour_scan.yaml.
  - Tasks (`HiMTaskBase`, `RoiScanTaskBase`; key optional, so RAMM / dummy / OPM runs are unchanged): a
    non-empty `sample_file` is read before any hardware call (missing / unreadable file: error, with the other
    problems for Hi-M); `sample.yml` (exact copy) written with the run files in the metadata folder, and its
    content added to metadata.yml as a top-level 'Sample' section after the template sections (the metadata
    templates have no such section; one in a template would be filled in place).
  - custom_config/Spinning_disk_config.cfg: `default sample path` and `sample template`.
  - Tests: section "sample file" in tests/test_logic_helpers.py (helper, configurator, dialog); (5b) in the
    run-folder section of tests/test_roi_scan.py; "(sample file)" cases in the sd_zen_folder block of
    tests/test_him.py.

### Experiment configurator and ROI scan

#### Changed

- Sample tag instead of the DAPI / RNA checkboxes (2026-11-05).
  - Experiment key `sample_tag` (string: DAPI, RNA, IF or a free tag of letters, digits and '-') replaces the
    booleans `dapi` / `rna` in the ROI multicolour scan definitions (spinning_disk, ramm, dummy and the two
    copies in yet_to_be_used/): `required: true`, `default: "DAPI"`.
  - Configurator: `sample_tag_label` / `sample_tag_comboBox` / `sample_tag_lineEdit` (Qt Designer) replace
    `dapi_CheckBox` / `rna_CheckBox` in FIELD_SECTIONS / FIELD_WIDGETS, the visibility function, the connections
    and the input widget list; combo items DAPI, RNA, IF, Free added in the code (the .ui has none); line edit
    enabled and visible only with Free, QRegularExpressionValidator `^[A-Za-z0-9-]+$`. Logic
    `update_sample_tag(tag)` replaces `update_is_dapi` / `update_is_rna`; saving is refused (log error
    "Experiment configuration not saved. ...", no file) when the tag is empty (missing required field) or invalid.
    Loading: DAPI / RNA / IF select their item, any other value selects Free and fills the line edit; former
    files with dapi / rna and no sample_tag: dapi -> DAPI, rna -> RNA, otherwise DAPI, with a warning.
  - `RoiScanTaskBase`: `sample_tag` read and checked before any hardware call (ValueError for an invalid tag;
    former files: dapi -> DAPI, rna -> RNA, otherwise no tag, with a warning); run folder
    `<root>/YYYY_MM_DD/NNN_Scan_<sample>_<tag>` and file names `scan_<prefix>_<tag>_<roi number>_ROI` (no tag
    part when the tag is empty); `is_dapi` / `is_rna` removed.
  - Tests: configurator section "sample tag and ZEN folder dialogs" in tests/test_logic_helpers.py; sample tag
    cases (5) in the run-folder section of tests/test_roi_scan.py; the test experiment files of test_roi_scan
    (and tests/data/roi_scan_experiment.yaml) use `sample_tag: DAPI`.
- Start folder of the two ZEN folder dialogs (2026-11-05): `load_ref_images_path_clicked` /
  `load_zen_saving_path_clicked` start in the folder of their field when it exists, otherwise in the new
  configurator logic option `default zen path` (ConfigOption `default_zen_path`, default ''), otherwise in the
  home folder (`_dialog_start_folder`), instead of the hardcoded "W:". custom_config/Spinning_disk_config.cfg:
  `default zen path: '/mnt/Experiments'`.

### Tasks

#### Added

- Autofocus report of Hi-M runs on the spinning disk (2026-11-05).
  - New `src/qudi/util/autofocus_report.py` (port of the standalone autofocus analysis script; matplotlib
    `Figure` only, no pyplot / GUI backend, numpy + csv instead of pandas): `report_run(metadata_folder,
    threshold=None, vmin=0.5, vmax=1.0)` writes `autofocus_correlation_heatmap.png` (ROIs x probes, ROIs whose
    mean score is below the threshold between red lines, colour bar "Autofocus score"),
    `ROI_probe_autofocus_summary.csv` (experiment_folder, roi_name, probe_name, correlation) and, with
    `autofocus_scores.csv`, `autofocus_drift.png` (drift sqrt(dy^2 + dx^2) per ROI and cycle: heatmap, and drift
    vs cycle with the median in bold); `summarize_folder(root_folder, ...)`: every run under a folder (same ROIs
    required), probes labelled "<probe> | <experiment folder>", global heatmap and CSV, warning when runs with
    and without `autofocus_scores.csv` (two different scores) are mixed. Command line:
    `python -m qudi.util.autofocus_report <folder> [--all] [--threshold T] [--vmin V] [--vmax V]`.
  - Inputs: `HiM_parameters.yml` (ROIs, probes, correlation_threshold - default 0.7), `correlation.npy`
    (cycles / probes x ROIs, transposed when needed; NaN = check not done), `autofocus_scores.csv` (probe label of
    each cycle from its RT column; legacy runs: probes in key order, with a note); a label count different from
    the cycle count is an error. Rows of correlation.npy are taken as cycles first when the matrix is square (the
    script assumed ROIs x probes in that case; both the task and the legacy software write cycles / probes x
    ROIs).
  - `HiMSDTask._cleanup`: report made after a normal end or an autofocus abort (flag set just before the
    abort), not after an interrupt or another error; after correlation.npy and before the metadata are queued
    for the server (figures copied too); an error is logged as a warning, the cleanup goes on.
  - Tests: `tests/test_logic_helpers.py` section "autofocus report" (qudi-core / legacy / aborted runs, label
    mismatch, several runs, ROI mismatch); `tests/test_him.py` (report after a normal end and an autofocus
    abort, not after an interrupt, report error logged as a warning).

### Tasks

#### Fixed

- Hi-M on the spinning disk: the autofocus check waited for ever on the first ROI (2026-11-05).
  - Cause: ZEN creates the image file of a block (still empty) as soon as it reaches the block, before the
    trigger. At the start of the experiment it creates `..._AcquisitionBlock1_pt1.czi`, then reports "ready";
    `HiMSDTask._create_data_folder` (after "ready") filled the list of seen autofocus images with the folder
    content, so pt1 was already "seen" and no new image ever appeared for the first ROI.
  - Fix (legacy rule, `check_for_new_autofocus_images`): the list starts empty; after ZEN's "done" trigger, the
    single image not in the list is the image of the ROI, and the listing becomes the snapshot for the next
    check.
  - Logs: references loaded (number, size, folder), start of each wait, a warning every
    `_AF_WAIT_WARNING_S` (60 s) while waiting with the number and the names (up to 5) of the new matching
    files, the file found.
  - Reading the new image: up to `_AF_READ_ATTEMPTS` (5) attempts, `_AF_READ_RETRY_S` (1 s) apart through
    `_zen_wait` (interruptible), a warning at each failure, the last error raised.
  - Tests (`tests/test_him.py`): image file of the first ROI present before "ready" (unit case and a full SD
    run), two ROIs in a row, "still waiting" warning and interrupt, read retries.

### Tasks

#### Added

- Hi-M on the spinning disk: online data transfer to the server; SD run folders always local (2026-11-05).
  - New `src/qudi/tasks/common/data_transfer.py`, `DataTransfer(log, destination_root, timeout_s)`: one daemon
    thread does every network operation (folders, write test, copies) inside try/except; `add`, `allow` /
    `pause` (paused at creation), `wait_idle(timeout)`, `flush(timeout)`, `test(timeout)`, `stop`; copy to
    `<dest>.part`, size check, `os.replace` (marked sent only then; a destination with the same size counts as
    sent); on error: warning, `.part` removed, file queued again, server marked down (one warning when lost,
    one info when back), write test every `RETRY_PERIOD_S` (60 s) until it passes; never disabled for the run.
  - `data_folders.local_dated_root`: `<save_path>/<YYYY-MM-DD>` (created, write-tested). `RoiScanSDTask` and
    `HiMSDTask` override a new hook `_choose_data_root` with it: their run folder is always
    `<save_path>/<YYYY-MM-DD>/<ZEN folder name>/metadata` (no server fallback, no pop-up). The other callers of
    `choose_data_root` (ROI scan / Hi-M base classes: dummy, RAMM) are unchanged.
  - `HiMSDTask`: experiment key `transfer_data` (configurator TransferData_checkBox; error before any hardware
    call when `save_network_path` is empty), new task option `transfer_timeout` (s, default 300). Before any
    hardware call: `DataTransfer` on `save_network_path` and a write test (10 s); if it fails, warning pop-up,
    the experiment continues. Files go to `<save_network_path>/<ZEN folder name>/`: the ZEN acquisitions
    `*_AcquisitionBlock2_pt*.czi` (recursive, relative path kept; Block3 at first, corrected 2026-11-05), listed at the start of the hybridization and
    of the photobleaching of each cycle, copied only during these fluidics steps (and the needle rinse);
    before the imaging: pause and wait for the copy in progress (at most `transfer_timeout`, not while the
    server is down). Cleanup, after the hardware reset: normal end -> last acquisitions; interrupt / error ->
    acquisitions left for a manual copy; in all cases the metadata folder (except the log), then
    `HiM_task.log` once closed; files not sent listed in one warning.
  - `HiMTaskBase._cleanup`: two empty hooks, `_end_of_run_files` (after the hardware reset, before the last
    log line) and `_after_run_log_closed` (after the log file is closed); dummy and RAMM unchanged.
  - `spinning_disk/him_epi.yaml`: `transfer_data` shown (was hidden, so always false).
  - Changes from the legacy (UploadDataWorker, launch_data_uploading, ...): files copied as they are (no
    czi -> tif conversion, no renaming), acquisitions `*_AcquisitionBlock2_pt*.czi` (as the legacy),
    write test of the destination instead of a ping to a fixed IP, failed files retried (the legacy disabled
    the transfer for the rest of the run after a 5 min timeout), metadata saved locally and copied only at the
    end, destination without a date folder.
  - Tests (`tests/test_him.py`): block `transfer` (DataTransfer) and Hi-M SD transfer cases in `sd_zen_folder`;
    the fake ZEN of the tests saves an acquisition per ROI and restarts its block count at each run;
    `tests/test_roi_scan.py` run folder section adapted to the local dated folder.

### Tasks

#### Added

- Hi-M on the spinning disk: autofocus quality check (2026-11-04).
  - New `src/qudi/tasks/common/autofocus_check.py` (numpy / scipy only): `load_reference_images`
    (autofocus_reference.npy, otherwise the *.czi in acquisition order - legacy rule),
    `read_autofocus_image` (first plane of a .czi, czifile imported when needed), `sort_czi_paths`,
    `preprocess` (binning by `BIN_FACTOR` = 2, minus gaussian blur `BACKGROUND_SIGMA` = 10) and
    `autofocus_score(ref, new) -> (score, shift_y, shift_x)`: zero-normalised cross-correlation (ZNCC,
    Pearson at every XY shift, FFT + integral images, same definition as skimage `match_template`) of the
    central `TEMPLATE_FRACTION` (500/1024: legacy crop [262:762] of a 1024 px binned image) of the
    reference over the new image; shift in original pixels; shapes from the images.
  - `HiMSDTask`: references read and checked before any hardware call (one per ROI, same shape),
    `correlation_threshold` in [-1, 1], new experiment key `autofocus_min_fraction` in [0, 1] (checked with the
    other problems); copy `autofocus_reference.npy` in the metadata folder; `_check_autofocus`: wait for the
    single new `*_AcquisitionBlock1_pt*.czi` (0.5 s polling, no timeout, interruptible), score / shift logged
    per ROI, pass -> new reference, fail -> warning (+ one if the ROI failed in the previous cycle), abort as
    soon as the minimum fraction of passed ROIs of the cycle can no longer be reached (error, cleanup; email
    alert left as TODO); `reference_images_<RT>.npy` and the fraction per cycle; `autofocus_scores.csv`
    (one row per check) and `correlation.npy` (cycles x ROIs, NaN for the checks not done, in the cleanup).
  - Experiment configurator: `autofocus_min_fraction` (Min_fraction_label / Zen_min_fraction_DSpinBox) wired
    as `correlation_threshold` (FIELD_SECTIONS, FIELD_WIDGETS, ZEN section, form refresh, logic
    `update_autofocus_min_fraction`); tooltips of both settings; `spinning_disk/him_epi.yaml`:
    `autofocus_min_fraction` (required, default 0.9).
  - New `src/qudi/util/autofocus_calibration.py`: replay of the check on a past ZEN experiment (CSV with the
    columns of autofocus_scores.csv, summary, optional PNG) to choose `correlation_threshold`.
  - Tests (`tests/test_him.py`, block `autofocus`; SD runs of `sd_zen_folder` and of the existing SD cases
    with references and fake autofocus images, `tests/_short.py` helpers).

### Tasks

#### Changed

- Spinning disk (ROI scan, Hi-M): qudi's files go to a folder named after the data folder ZEN creates
  (2026-11-04).
  - `common/imaging_steps.py`, `SDImagingMixin`: ZEN folder detection on again, read only
    (`_zen_folders`, `_find_new_zen_folder`: 10 attempts 1 s apart, errors for no / several new folders,
    `_zen_wait`), new `_zen_saving_path_problems` (missing, not a folder, cannot be listed). The former
    `_create_zen_metadata_folder` (wrote in the ZEN folder) is not restored. The "not used" comments are
    removed.
  - `common/data_folders.py`: `create_mirror_folder(root, zen_folder)` -> `<root>/<ZEN folder name>/metadata`
    (`metadata_<HHMMSS>` when that folder already holds files).
  - `RoiScanSDTask`, `HiMSDTask`: `zen_saving_path` required again (checked before any hardware call),
    `save_path` required, `save_network_path` optional; root from `choose_data_root` as before; folders of
    `zen_saving_path` listed before the ZEN ready wait, new folder found after it; files in the mirror
    folder; prefix = folders in `zen_saving_path` before ZEN started + 1. Nothing is written in the ZEN
    folder. Hi-M SD also copies the injections file as `injections.yml`. Dummy and RAMM unchanged.
  - Hi-M log file (`HiMTaskBase`, all setups): records of the run (`qudi` logger: task and modules) kept in
    memory from the start of `_run` (first line 'Hi-M task started - experiment file ...'), written to
    `<run folder>/HiM_task.log` once the folder exists ('time - level - logger - message', INFO), closed
    by `_cleanup` after its last line 'Hi-M task ended ...' (also after an error or an interrupt; dropped
    without a run folder).
  - Experiment definitions `spinning_disk/roi_multicolour_scan.yaml`, `spinning_disk/him_epi.yaml`:
    `zen_saving_path` shown and required again.
  - Tests: `test_roi_scan.py` run folder section (fake ZEN folder; mirror folder, server unreachable,
    `zen_saving_path` missing / not a folder, no / two new ZEN folders, `create_mirror_folder` with an
    existing metadata folder); `test_him.py` block `sd_zen_folder` (mirror folder, `HiM_task.log`,
    errors, interrupt, dummy log file), `sd_z_planes` and SD checks adapted.

### Tasks

#### Changed

- Hi-M on the spinning disk: the number of z planes is no longer used (2026-11-04).
  - `him.py`: `_EXPERIMENT_KEYS` documented as the required keys a setup subclass may override;
    `num_z_planes` is read, written in `HiM_parameters.yml` ('number of z planes') and passed to
    `fill_run_metadata` only when it is one of these keys (`_uses_z_planes`). Base, dummy and RAMM
    placeholder unchanged.
  - `HiMSDTask`: `_EXPERIMENT_KEYS` without `num_z_planes`; an SD experiment file that still has it is
    accepted, the value is ignored (no warning); `metadata.yml` keeps the template's `number_z_planes`.
    Docstring updated.
  - `custom_config/custom_experiments_config/spinning_disk/him_epi.yaml`: `num_z_planes` field removed.
  - `common/imaging_steps.py`: the 'Waiting for ZEN "ready"' progress call of `SDImagingMixin._prepare_imaging`
    gets its missing step argument ('ZEN'); without it every SD run stopped with a TypeError.
  - `tests/test_him.py`: block "number of z planes" (word `sd_z_planes`): SD with and without `num_z_planes`,
    dummy still requiring it, configurator field hidden for the SD Hi-M experiment; block selection words
    generalised (`metadata`, `sd_z_planes`).

### Tasks

#### Added

- ROI scan and Hi-M: experiment file copy and microscope metadata in the run folder (2026-11-04).
  - New `src/qudi/tasks/common/run_metadata.py`: `copy_experiment_file` (byte copy as
    `experiment_config.yaml`), `load_metadata_template` / `set_metadata_field` (moved from
    `psf_stack_opm.py`, same behaviour), `write_metadata` (YAML, template key order), `fill_run_metadata`
    (Time and the Acquisition fields known to the ROI scan / Hi-M), `optional_metadata_template`.
  - Task option `metadata_template` (optional) on `RoiScanTaskBase` and `HiMTaskBase`: not set -> one
    warning 'no metadata template set - metadata.yml not written'; missing or unreadable file -> error
    before any hardware call (Hi-M: reported with the other problems).
  - ROI scan: with parameters.yml, `experiment_config.yaml` and `metadata.yml` (Time; Acquisition:
    sample_name, laser_lines, laser_power_(%), number_z_planes when the experiment file has it,
    roi_list_(xyz) of the ROIs of the run). Hi-M: same, with all ROIs, and Fluidics: hybridization /
    photobleaching (lists of the injections file). parameters.yml / HiM_parameters.yml unchanged.
  - PSF task: imports the two moved helpers; its metadata files are unchanged.
  - Configs: `metadata_template` in the ROI scan and Hi-M entries of `Spinning_disk_config.cfg` (template
    of the basic imaging GUI), commented in `RAMM_config.cfg`, `dummy_config.cfg` dummy tasks ->
    `Spinning_Disk_setup.cfg` of the repository. Task docstrings updated.
  - Tests: `tests/_short.py local_options` points a configured template to the repository's file;
    `test_roi_scan.py` "run folder and run files" section (template set / not set / wrong or unreadable),
    `test_him.py` run files case (`metadata` word runs only it); dummy_config entry checks of
    `test_him.py` and `test_fluidics.py` updated. Fixes in `test_roi_scan.py`: a case label with a
    slash used in a file name; the log handler added once per logger.

### Tasks

#### Added

- Hi-M on the spinning disk: ZEN settings pop-up before any hardware call, as in the ROI scan (2026-11-04).
  - `common/imaging_steps.py`, `SDImagingMixin._confirm_zen_settings(loops)`: logs the channels (imaging
    sequence order) and the number of acquisition loops, then shows the modal box 'ZEN settings' with the
    ROI-scan text (`ask_confirmation`). `RoiScanSDTask._confirm_before_start` uses it with the number of
    ROIs of the run (same box and log lines as before).
  - `him.py`: hook `HiMTaskBase._confirm_before_start()` called after all checks, before the plan, the
    data folder choice and any hardware call or GUI lock; False -> 'Hi-M experiment cancelled by the
    user', result `{'cancelled': True, 'cycles_done': 0}`, nothing to restore. Default True (dummy and
    RAMM placeholder unchanged). `HiMSDTask`: loops = number of cycles x number of ROIs; the warning line
    'ZEN: number of acquisition loops = ...' of `_prepare_imaging` is removed.
  - `tests/test_him.py`: the SD runs answer the ZEN settings box; the check of the removed warning line
    is replaced by a check of the box text and of the two log lines.

### GUI

#### Added

- Experiment configurator: folder buttons for the local and the server data folder (2026-11-03).
  - `ui_exp_configurator.ui`: `local_path_pushButton` next to `save_path_LineEdit`, `network_pushButton`
    next to `save_network_path_LineEdit`.
  - `exp_configurator_gui.py`: `load_local_path_clicked` / `load_network_path_clicked` open a folder
    dialog ('Select the local folder for the data' / 'Select the server folder for the data') starting in
    the folder of the field if it exists, otherwise in the logic's `default path imagedata` /
    `default network path`, otherwise the home folder; the chosen folder goes into the field (and from
    there into the logic's config). Tooltips 'Choose the local folder' / 'Choose the server folder'.
  - Each button is listed with its field in `FIELD_WIDGETS` and in the save section visibility code,
    so it is shown exactly when its field is.
  - Test: section "configurator: local / server folder buttons" in `tests/test_logic_helpers.py`.

### Tasks

#### Changed

- ROI scan and Hi-M: run folder created by qudi, on the server folder or in the local folder
  (2026-11-03).
  - New `src/qudi/tasks/common/data_folders.py`:
    - `choose_data_root(task, network_path, local_path)`: server folder when it is set and writable
      (write test in its `YYYY_MM_DD` folder); otherwise local folder. A server folder that is not
      reachable gives a warning in the log and a non-modal pop-up; a local folder that cannot be written
      is an error before any hardware call.
    - `create_run_folder(root, kind, sample_name, suffix='')`: `root/YYYY_MM_DD/NNN_<kind>_<sample><suffix>`.
  - `roi_multicolour_scan.py`, all setups: experiment keys `save_path` (required) and
    `save_network_path` (optional); root chosen after the ZEN settings pop-up, before any hardware call;
    run folder `NNN_Scan_<sample>[_DAPI|_RNA]`, movie names unchanged. `_create_directory` replaced by
    `create_run_folder`. The SD task no longer reads `zen_saving_path`.
  - `him.py`, all setups: `save_path` required, `save_network_path` optional; run folder
    `NNN_HiM_<sample>` with `HiM_parameters.yml` and `movie_name.txt`. SD file names now carry the
    prefix: `scan_<NNN>_<RT>_<roi>_ROI`. The SD task no longer reads or checks `zen_saving_path`.
  - `common/imaging_steps.py`: ZEN data folder detection kept but commented out, and its calls in
    both SD tasks too.
  - Experiment definitions `spinning_disk/roi_multicolour_scan.yaml`, `spinning_disk/him_epi.yaml`,
    `dummy/roi_multicolour_scan.yaml`, `dummy/him.yaml`: `save_path` shown and required,
    `save_network_path` shown and optional (default `default network path`); `zen_saving_path`
    hidden and optional where present.
  - Tests: the ZEN data folder section of `tests/test_roi_scan.py` is replaced by a "data folder
    (server / local)" section; the SD experiment files of the other ROI scan sections and the Hi-M
    SD checks of `tests/test_him.py` are adapted (run folder created by qudi, prefixed names; the
    "no / two new ZEN folders" and "zen_saving_path not a folder" checks removed, the
    `zen_ref_images_path` check kept).

### Documentation

#### Changed

- Test suites organised by component instead of by change (2026-11-03). What they check is unchanged.
  - Seven suites in `tests/`, one section per feature (`# --- <feature> ---`, also printed at run time):
    - `test_roi_path.py` (open path, closed tour, optimize action);
    - `test_logic_helpers.py` (data folders in the logic, random ROI list helper);
    - `test_task_runner.py` (progress display, parameter hints, start / end warning dialogs);
    - `test_photobleaching.py`;
    - `test_roi_scan.py` (progress display, start ROI, ZEN settings pop-up, ZEN data folder);
    - `test_fluidics.py` (fluidics task, probe valve from the injections file);
    - `test_him.py` (Hi-M task, probe valve from the injections file).
  - The 13 per-change files they replace were removed.
  - Checks present twice are kept once:
    - dummy_config entry of `roi_multicolour_scan_dummy`;
    - dummy modules activate (fluidics);
    - dummy_config entry of `him_dummy`;
    - "no Qt warning" (Hi-M).
  - The fluidics needle warning check of the former ZEN checklist suite is merged into the fluidics
    needle check, which now also checks the box title.
  - `tests/run_suites.py` lists the new suites; `docs/TESTING.md` gets an "Organisation" section
    (suites, rule for adding cases, pointer to `docs/test_plan.md`).

#### Added

- Testing rules and test suites in the repository (2026-11-03).
  - `docs/TESTING.md`: standing testing rules (qudi-core 1.8 only; short dummy settings; prompt cases
    first, then the regression suites; check the order and synchronization of the hardware calls,
    not durations; pure logic tested directly with stand-ins) and where the test files are.
  - `tests/`: the regression suites, moved from the development scratch space, plus
    `tests/run_suites.py` (runs them and prints pass / fail and the run time of each).
    - Suites: ROI path / tour / optimize, random ROI list, parameter hints, task progress,
      photobleaching progress, ROI scan progress, fluidics task, probe valve (fluidics, Hi-M), Hi-M.
    - Shared short settings in `tests/_short.py` and shared data in `tests/data/` (fluidics and Hi-M
      injections, experiment templates, 2-ROI list): 5 µl injections, 1 s incubations, 1 s rinse,
      0.2 s dummy imaging, 2 ROIs / 2 probes.
    - Durations are shortened only in the modules and task instances built by the tests
      (task attributes, module poll intervals, the dummy valve wait), never in the classes or in
      `dummy_config.cfg`.
  - What the suites check is unchanged. They were adapted only to the shorter data:
    - counts derived from the number of ROIs;
    - live-update counts and minimum gaps relative to the shortened progress interval;
    - a 3 s incubation where a live countdown is checked.
  - Comparisons with a former copy of a module (same calls as before a change, same widget size)
    now run only when that file is given on the command line; otherwise they print `[SKIP]`.
    `test_task_progress.py`: `photobleaching_ramm_dummy` is popped only if present (no longer in
    `dummy_config.cfg`).
  - Not shipped: `test_roi_scan_start.py`, superseded by `test_param_hints.py` (`start_roi` takes ROI
    names only since the parameter hints change; its index cases fail by design). No part existed
    only for qudi-core 1.7: the stand-in modules keep both the class name and `_meta['mro']`.
  - Run time on qudi-core 1.8, before -> after (s):
    roi_path 6 -> 2, roi_tour 9 -> 9, roi_optimize 17 -> 3, random_roi_list 9 -> 9,
    param_hints 65 -> 35, task_progress 239 -> 53, photobleaching_progress 51 -> 26,
    roi_scan_progress 53 -> 22, fluidics_task 359 -> 56, probe_valve 424 -> 78, him 630 -> 123,
    probe_valve_him 999 -> 181; total about 48 min -> 10 min.
  - Checks older than the code, updated to the current code (all suites pass):
    - `test_roi_scan_progress.py`: the ROI scan progress is 'j/M - <roi>' (was expected as
      'j/M - ROI j/M - <roi>'); the docstring of `RoiScanTaskBase` and the loop comment in
      `tasks/roi_multicolour_scan.py` corrected to the same text (comments only);
    - `test_task_progress.py`: the photobleaching task is a `ProgressModuleTask` and shows its
      progress per ROI in the Task Runner window (was expected without progress).

#### Changed

- Docstrings and comments in `src/` (2026-10-14): they describe the code (what,
  why, constraints), never who asked for it or where it was discussed.
  Attributions such as "per discussion with JB", "per JB (date)", "found by
  JB" were removed and the technical reason kept
  (`tasks/roi_multicolour_scan_sd.py`, `hardware/camera/teledyne/kinetix.py`,
  `hardware/camera/hamamatsu/orca_flash4.py`). The dated "Modified with Claude
  code ..." change histories in 24 module headers were replaced by the single
  line "Modified with Claude code (Anthropic)"; the history lives in this
  changelog. The constraints those histories mentioned were checked to be
  documented next to the code concerned (e.g. kinetix `set_image` 1-based ->
  0-based ROI conversion, `get_name` returning the configured camera name, the
  task-runner "options:" rules, the photobleaching interrupt / TTL warnings).
  Kept unchanged: Author lines, license headers, `TODO (JB, date)` notes,
  config paths and user-facing strings. Comments / docstrings only: for every
  modified file, `ast.dump` with docstrings removed is identical before and
  after.

### Cameras

#### Added

- Completed the Hamamatsu ORCA-Flash4.0 hardware module (`HCam`) on top of the
  official DCAM-API v4 bindings (`dcam.py`, `dcamapi4.py`), following the
  structure and conventions of the Kinetix module:
  - live acquisition in a DCAM ring buffer, single-image acquisition, and
    fixed-length movie acquisition (buffer allocated at each start);
  - `get_most_recent_image` returns `(frame, number of acquired frames)` and
    `get_acquired_data` returns a `[n_frames, height, width]` stack;
  - ROI selection (1-based, inclusive limits) automatically enlarged to the
    steps accepted by the camera;
  - external-trigger acquisition for the synchronized Hi-M imaging (external
    edge trigger, "trigger ready" and exposure output triggers);
  - new config options: `live_buffer_frames`, `trigger_ready_channel`,
    `exposure_out_channel`, `output_trigger_polarity`.
- Added `abort_movie_acquisition` (default: stop the acquisition) to
  `CameraInterface`.
- Multi-camera support (2026-09-21), to select one camera among up to three on
  microscopes that have several cameras:
  - new interfuse `hardware/interfuse_hardware/camera_interfuse.py`
    (`CameraInterfuse`): three connectors (`camera_1` mandatory, `camera_2` and
    `camera_3` optional) and one active camera to which every call of
    `CameraInterface` is forwarded; a camera that fails to activate is removed
    from the list; duplicated camera names are made unique; the selected camera
    is reset to its default state (exposure and gain measured at activation,
    full sensor); other attributes (e.g. Andor-specific methods) are forwarded
    to the active camera;
  - `CameraInterface`: optional `get_available_cameras`, `get_active_camera`,
    `set_active_camera` and `get_camera_type` (defaults for a single camera);
  - `camera_logic`: `get_available_cameras`, `get_active_camera`,
    `select_camera(name)` and the signal `sigCameraChanged(str)`; the switch is
    refused while the camera is busy (live, saving, synchronized acquisition);
    the initialization from the hardware was moved to `_init_from_hardware()`
    so that the capabilities are read again after each switch;
  - `basic_imaging_gui`: the `camera_comboBox` is filled from the logic
    (hidden if only one camera is available) and emits `sigSwitchCamera`; it is
    disabled unless the camera is idle and the lasers and the brightfield are
    off; after a switch the indicators, the settings dialogs, the ROI selection,
    the image rotation, the contrast, the displayed image and the save settings
    are reset (`_refresh_camera_ui`);
  - `custom_config/dummy_config.cfg` now uses three dummy cameras of different
    sizes behind the interfuse to test the selection in the GUI.
- Camera activation failures (2026-09-22): a camera module that cannot be
  initialized now logs the error instead of raising it (Kinetix as before,
  ORCA changed) and reports it with the new optional
  `CameraInterface.is_available()` (default `True`). The camera interfuse
  leaves such a camera out of the list (so it is not in the combo box) while the
  interfuse, the logic and the GUI are still activated with the other cameras;
  the interfuse (or the logic, for a single camera) only raises a clear error if
  no camera is available. The Kinetix `on_deactivate` no longer fails when the
  camera was not initialized.
- Dummy camera: new option `simulate_activation_failure` (default `False`) to
  simulate a camera that cannot be initialized (error logged, `is_available()`
  returns `False`), so that this behavior of the interfuse, the logic and the
  GUI can be tested with the dummy config (`dummy_config.cfg`).
- `basic_imaging_gui`: the display is fully reset when the camera is changed
  (image, rubberband, contrast controls, and the view is fitted to the size of
  the first image of the new camera).
- Generalized the two remaining Andor-specific special cases that were
  detected by matching the camera name (`get_name() ==
  'iXon Ultra 897'/'iXon Ultra 888'`) in `basic_imaging_gui` and `camera_logic`
  (2026-09-22), following JB's review of these special cases:
  - `CameraInterface.get_cycle_time()` (optional, default:
    `get_exposure()`): the real time elapsed between two consecutive frames,
    for cameras whose acquisition cycle adds overhead beyond the requested
    exposure (Andor's kinetic time). Overridden by the Andor iXon Ultra
    (`get_cycle_time` delegates to the existing `get_kinetic_time`).
  - `camera_logic.can_spool`: a capability flag (same pattern as `has_gain` /
    `has_temp`), `True` only if the active camera exposes `set_spool`
    (currently only the Andor iXon Ultra); refreshed in `_init_from_hardware`
    so it stays correct across a camera switch. Spooling itself was
    deliberately left out of `CameraInterface`: it is a hardware-specific,
    tif/fits-only acquisition mode, not a capability every camera is expected
    to have.
- Added a TODO at the top of `ixon_ultra_888.py` (2026-09-22) as a reminder to:
  test spooling thoroughly and make sure it is only used when the user
  explicitly asks for it; check that live acquisition and movie acquisition
  both work properly full-frame without crashing the camera; and test both of
  these together with a ROI set, not only full frame.

#### Changed

- `logic/camera_logic.py` (2026-10-14): `start_single_acquisition()` returns
  the acquired image when it is valid, otherwise None. Shutter handling,
  `_last_image` / `sigUpdateDisplay`, the "no image" warning,
  `stop_acquisition` and `sigAcquisitionFinished` are unchanged; the snap
  button (Qt signal) ignores the return value.

- Debug prints silenced (2026-10-14): the `*** DEBUGGING ***` prints are off
  by default, each module keeps its own switch. `hardware/camera/teledyne/kinetix.py`:
  new module flag `verbose = False` (set True to print every decorated
  hardware call); `decorator_print_function` prints only when `verbose` is
  True, and now uses `functools.wraps` so the decorated methods keep their
  names and docstrings. `logic/camera_logic.py`,
  `gui/basic_imaging/basic_imaging_gui.py` and
  `hardware/camera/andor/ixon_ultra_888.py`: `verbose = True` -> `False`
  (the `mouse_area_selected` print in basic_imaging_gui was already gated by
  `if verbose:`). Decorators kept; nothing converted to logging.

- `CameraInterface.get_gain_limits` is no longer abstract (default `(0, 0)`),
  so that cameras without gain control (Kinetix, ORCA) can be instantiated.
- `CameraInterface.get_most_recent_image` now has the `copy` argument used by
  `camera_logic`; the return conventions of the acquisition methods are
  documented in the interface.
- `CameraInterface` now documents one contract shared by all cameras (Kinetix,
  ORCA, dummy): `True` = success for every bool-returning method, 2D images
  `[h, w]` / stacks `[n, h, w]`, `get_size` = full sensor `(width, height)`,
  `start_single_acquisition` returns the frame (or `None`),
  `get_most_recent_image` returns `(image | None, frame_count)`.
- `camera_logic` no longer depends on the camera type: the `cam_type` /
  `POLLING_CAMERAS` branching was removed (only the Andor-specific temperature
  setpoint test remains). It uses the public hardware calls only, ignores
  frames that are `None`/empty (`_is_valid_image`) and remembers the frame
  count given to `prepare_camera_for_multichannel_imaging` (`_n_frames_prepared`)
  so that `start_acquisition` needs no camera-specific argument. Its public API
  is unchanged (`basic_imaging_gui` untouched).
- Kinetix and ORCA: `set_image` and `start_movie_acquisition` now return
  `True` on success; `get_most_recent_image` returns `(None, 0)` when no frame
  is available; Kinetix `start_single_acquisition` returns `None` on failure.
- `camera_logic`: `get_kinetic_time()` (Andor-only) replaced by
  `get_cycle_time()`, which now relies on the new optional
  `CameraInterface.get_cycle_time` (defaults to `get_exposure()` for every
  other camera); `_kinetic_time` attribute renamed to `_cycle_time`
  accordingly; `start_spooling` now checks `can_spool` itself and
  logs-and-returns instead of letting an unsupported camera raise
  `AttributeError` on `set_spool`.
- `basic_imaging_gui`: the exposure/kinetic-time display (previously
  duplicated in `_update_camera_setting_widgets` and `update_exposure`) was
  factored into one helper, `_update_exposure_display`, driven by
  `camera_logic.get_cycle_time()` (shown as "Cycle time" whenever it differs
  from the exposure) instead of a name check on the camera. The three spots
  that decided whether to use spooling (`save_video_accepted`,
  `save_video_clicked`, `video_quickstart_clicked`) now use
  `camera_logic.can_spool` instead of the camera name; while at it, every
  branch now explicitly sets both `_video`/`_spooling` (previously only one of
  the two flags was set in some branches, which could leave a stale flag after
  a camera switch).
- The dummy camera was rewritten as a time-based simulation (frames produced at
  the exposure rate, synthetic scene with orientation marker, ROI, live, movie,
  abort, no-live mode) following the same contract, so it can be used to test
  the GUI and the tasks without hardware. Andor-specific simulation helpers
  were kept.
- The ORCA module now raises an error when the camera cannot be initialized
  (instead of logging it and staying active in an unusable state), and uses
  `camera_id` to select the camera when several are connected.

#### Removed

- Removed the ORCA code inherited from the legacy `hamamatsu_camera` wrapper
  (`setPropertyValue`, `getFrames`, ...), which is not available with DCAM-API v4.
- Removed the ORCA acquisition-mode methods (no equivalent property on the
  ORCA-Flash4.0).
- Removed `custom_config/dummy_multicamera_config.cfg`: this was a standalone
  three-dummy-camera + interfuse config created while developing the
  multi-camera selection feature, made redundant once `dummy_config.cfg`
  itself was updated to the same three-camera + interfuse setup (see
  "Multi-camera support" above).

#### Fixed

- Fixed the undefined variable `exc` in the exception handler of the live loop
  of `camera_logic`.
- Fixed the ORCA imports and the duplicated `get_size` definition.
- Removed the duplicated call of `init_save_settings_ui()` in `basic_imaging_gui.on_activate`, which created the save dialog twice.
- Kinetix `set_image` now clears the previous ROI (`reset_rois()`) before setting the new one: pyvcam appends ROIs on sensors supporting several regions, which made the reset to full sensor fail with "New ROI overlaps existing ROI".
- Andor iXon Ultra (`ixon_ultra_888.py`) : the module did not yet satisfy
  `CameraInterface`:
  - `get_image_size` was missing, so the class could not be instantiated, and
    `get_size` returned the current, possibly ROI-reduced size instead of the
    full sensor (fixed first, 2026-09-22).
  - Return-value convention (2026-09-22): `set_exposure`, `set_gain`,
    `set_image`, `start_live_acquisition`, `start_movie_acquisition` and
    `abort_movie_acquisition` now return `True` on success (some used to
    return `True` on error, `set_image` returned an error code);
    `start_single_acquisition` now blocks and returns the acquired frame (or
    `None`) instead of an error flag; `get_most_recent_image` now takes the
    `copy` argument used by `camera_logic` and returns `(image, frame_count)`,
    `None` if no frame is available; `get_acquired_data` now returns `None`
    (instead of a zero-filled array) when the data could not be retrieved.
  - Added `is_available()` / `self._available`, set only once `on_activate`
    has fully succeeded, and guarded `on_deactivate` so that it does not fail
    if activation did not complete - same pattern as Kinetix, ORCA and the
    dummy camera, so that this camera failing to activate no longer brings
    down the interfuse, the logic and the GUI.
  - While doing this, found and fixed a pre-existing bug in `on_activate`:
    the camera-initialization check compared `Error_Codes.DRV_SUCCESS` (an
    enum member) directly to `ret` (the plain integer the SDK returns), which
    could never be `True`; replaced with the same `check_error`/
    `get_key_from_value` pattern used by every other SDK call in this module.
  - Fixed the `ConfigOption(..., 'False')` string/boolean issue for
    `_has_temp` / `_has_shutter` / `_has_gain` / `_support_live_acquisition`
    (2026-09-22): the default was the string `'False'`, which is truthy in
    Python, so `has_temp()` / `has_shutter()` / `has_gain()` /
    `support_live_acquisition()` would all report `True` whenever a config
    file left these keys unset - the opposite of the intended default.
    Changed the defaults to the boolean `False`; no config file in the repo
    references this camera yet, so nothing depended on the old behaviour.
    This closes the review shared with JB on 2026-09-22 - the module now
    fully satisfies the common camera contract (`camera_interface.py`).
- `camera_logic.save_to_ome_tif`: fixed a crash (`TypeError`, `None * i`) that
  occurred for every non-Andor camera, because the OME-TIFF metadata key it
  read (`'kinetic_time_(s)'`) was only ever populated for the Andor camera.
  `basic_imaging_gui._create_metadata_dict` now always records a generic
  `'cycle_time_(s)'` key (from the new `camera_logic.get_cycle_time()`), and
  `save_to_ome_tif` falls back to the exposure time if that key is still
  missing from older saved metadata.
- Two bugs found by JB while running the multi-camera checklist on real
  ORCA + Kinetix hardware (`docs/test_plan.md`, 2026-09-28 - everything else
  in that round passed):
  - **Kinetix `set_image()` cropped every ROI, including a "reset to full
    sensor", by 1 pixel in both directions** (3199x3199 instead of
    3200x3200). `hstart`/`vstart` are 1-based (first pixel = 1, the same
    convention `camera_logic.py` uses for every camera - see ORCA's
    `set_image` docstring), but were passed straight through to pyvcam's
    0-based `set_roi()` (missing `- 1`), and the ROI size was computed as
    `end - start` instead of `end - start + 1`. Fixed in `kinetix.py`;
    `set_image` also assigned `self._width`/`self._height` from the wrong
    (swapped) axis, which `get_acquired_data()`'s movie-buffer shape was
    unwittingly relying on to come out in the right (height, width) order -
    that buffer allocation was updated to match now that the swap is gone.
    Not present on the ORCA, which already did the `- 1`/`+ 1` conversion
    correctly.
  - **The multi-camera selector showed a cryptic hardware-queried name**
    (pyvcam's own model string for the Kinetix, the DCAM model/serial string
    for the ORCA) instead of the `camera_name` given in the config file.
    `CameraInterfuse._register_camera` builds the selector's display name
    from `get_name()` (see `camera_interfuse.py`'s own docstring), and both
    `kinetix.py` and `orca_flash4.py`'s `get_name()` queried the hardware
    for an identifier instead of returning the already-existing
    `camera_name` `ConfigOption` - the pattern `dummy_camera.py` and
    `ixon_ultra_888.py` already used. Both now return `camera_name`
    directly; the hardware-queried model/serial string is still logged once
    at activation, for provenance.
  - Verified with a new mock test (`t14_kinetix_roi_fix.py`, loading the real
    `kinetix.py` against a faked pyvcam): the full-sensor reset now measures
    exactly 3200x3200, a non-square ROI lands on the correct (non-swapped)
    axis and reaches pyvcam's `set_roi()` with the correctly 0-based
    coordinates, `get_name()` returns the configured name, and
    `get_acquired_data()`'s buffer shape matches a non-square frame.

### Stages

#### Changed

- `hardware/multi_axis_translation_stage/tiger_ASI.py` + `OPM_config.cfg`
  (2026-10-13): **fast idle detection on the ASI Tiger (OPM stage)**. The
  OPM PSF timing log showed `roi_logic.stage_wait_for_idle()` taking
  513-528 ms for every 0.2 µm z step (79 % of the acquisition time):
  `wait_for_idle()` queried the status once, the stage was still busy right
  after the move, and the loop slept a fixed 0.5 s before the next query.
  - New config options, validated at activation (out of range -> clear
    error, module stays deactivated): `idle_poll_interval_s` (default
    0.02 s, range [0.005, 1.0]) and `settle_time_s` (default 0 s, range
    [0, 1.0]).
  - `wait_for_idle()`: first status query immediately, then one query every
    `idle_poll_interval_s` while busy; once idle, waits `settle_time_s` once
    (if > 0) so the position is stable before an image. Timeout
    (`_timeout`) logic, error message and `False` return unchanged.
    Docstring fixed (it said "checks every 1 s").
  - Unchanged: the 0.5 s wait in `on_deactivate` (waits for the serial port
    to close, not a status-polling loop), `write()`'s 0.1 s retry delay, the
    serial settings. `MS2000_ASI.py` keeps the 0.5 s poll for now.
  - Class docstring: Tiger config example (was an MS2000 one) with both
    options. `OPM_config.cfg`: `tiger` gets `idle_poll_interval_s: 0.02` and
    `settle_time_s: 0.0`.

### ROI logic

#### Added

- ROI path optimization (2026-10-23): the "optimize path" action of the ROI
  GUI reorders the current ROI list along the path of shortest stage-move
  time, the first ROI staying first.
  - `util/roi_path.py` (new, pure numpy, no qudi import):
    `optimize_open_path(xy, speeds, start, n_restarts, seed)` and
    `path_cost(xy, order, speeds)`. The move time between two points is
    `max(|dx| / vx, |dy| / vy)` (x and y move together), on an open path (no
    return). Up to 12 points: exact (Held-Karp). Above: nearest neighbour +
    2-opt, repeated from `n_restarts` random orders (fixed seed, so the
    result is deterministic), and the best path is kept.
  - `logic/roi_logic.py`: `optimize_roi_order(path)` does the following:
    - saves a backup `<name>_before_optimization_<YYYYMMDD_HHMMSS>` first (if
      that fails: error, False, list untouched);
    - reads the x / y speeds from `get_stage_velocity` (equal speeds if
      unavailable);
    - reorders the ROIs keeping the full (x, y, z) and the list metadata;
    - renames them `ROI_{N+1}`... after the highest current number, so a
      later `add_roi` continues after the new last name;
    - renames the list `<name>_optimized_<stamp>`, saves it as a new file,
      sets the first ROI active and refreshes the GUI (same signal as after
      a load);
    - logs the estimated move time before / after.
    Fewer than 3 ROIs: nothing to do, no file.
  - `save_roi_list(path, filename, overwrite=True)` now returns a bool and
    with `overwrite=False` refuses to replace an existing file (error,
    False). Save button behaviour unchanged (overwrites); a failed save is
    now logged as an error instead of a warning.
  - `gui/roi_manager/roi_gui.py` / `ui_roi_gui.ui`: `optimize_path_Action`
    (toolbar, replaces `add_interpolation_Action` there) sends the folder of
    the save path field to the logic; the action is disabled with the other
    ROI actions while a task holds the ROI lock; new tooltip.
  - `util/make_random_roi_list.py` (new, command line, no change to any
    hardware / logic / GUI module): writes a ROI list file with N random
    ROIs for testing on a computer without a stage,
    `python -m qudi.util.make_random_roi_list --n 25 --x-range 0 10000
    --y-range 0 10000`.
    - Options: `--z` or `--z-range`, `--seed`, `--name` (default
      `random_<n>_rois`), `--folder` (default: current folder),
      `--first-number`, and `--creation-time` (fixed value -> identical
      file for identical arguments).
    - The list is built with `RegionOfInterestList` / `to_dict()` of the ROI
      logic: names `ROI_001`... and origin (0, 0, 0).
    - An existing file is never overwritten (error, exit code 1); the
      helper prints the path and the number of ROIs.
    - Tested: files load in the ROI GUI ("Load list", N markers, also
      N = 0); same seed -> same ROIs. End to end: 30 generated ROIs ->
      load -> optimize path -> backup + optimized file, ROI_031..ROI_060 in
      the new order (146.3 s -> 38.2 s estimated).
  - Tests: exact = brute force (5-9 points), 2-opt within 2 % of exact
    (10-12 points, worst 0.00 %), shuffled grid -> serpentine, 40 points in
    0.2 s; logic + GUI offscreen with the dummy stage (25 ROIs: 121.6 s ->
    33.0 s estimated, ROI_026..ROI_050, backup identical, no overwrite,
    0/1/2 ROIs untouched), on qudi-core 1.7 and 1.8.
  - Closed tour (2026-10-23): the optimized order now also avoids long
    moves, in particular the return from the last ROI to the first one
    (tasks go back to the first ROI after each scan / Hi-M cycle). Same cost
    per move.
    - `util/roi_path.py`: new `optimize_closed_tour(xy, speeds, start,
      tolerance=0.02, n_restarts, seed)` with helpers `tour_cost` and
      `longest_move` (both include the closing move).
      - Objective: total time of the closed tour. Up to 12 points: exact
        (Held-Karp). Above: nearest-neighbour tour + 2-opt and Or-opt
        (blocks of 1-3 points moved, either orientation) until no
        improvement, repeated from `n_restarts` random tours (fixed seed).
      - Tie-break: among the tours found within `tolerance` of the best
        total, the one with the smallest longest move is kept.
      - The order starts at `start`, in the direction whose first move is
        shorter.
      - `optimize_open_path` / `path_cost` are unchanged and still tested,
        but no longer used by the ROI logic.
    - `logic/roi_logic.py`: `optimize_roi_order` uses `optimize_closed_tour`
      (start 0, class attribute `path_tolerance = 0.02`). The log line gives
      the closed total and the longest move before -> after ("total ... s
      -> ... s, longest move ... s -> ... s (incl. return to first ROI)").
      Backup, new list, renaming and GUI refresh are unchanged.
    - Tests:
      - closed exact = brute force (5-9 points); heuristic within 2 % of
        exact on 10-12 points (worst 0.00 %);
      - 30 / 50 random points (10 sets) compared with the open-path order
        evaluated as a closed tour: total never worse (e.g. 50 points
        55.6 s -> 50.5 s) and longest move much shorter (8.2 s -> 2.3 s);
      - tolerance 0 gives the best total found; 0.02 gives a longest move
        <= that of tolerance 0 (shorter in 5/12 sets, total +1.55 % at
        most);
      - the first index is always `start`; 50 points in 0.3 s;
      - logic / GUI with the dummy stage (25 ROIs: total 124.1 s -> 36.0 s,
        longest move 8.8 s -> 3.7 s);
      - end to end with `make_random_roi_list` (30 ROIs: files written,
        markers ROI_031..ROI_060 in the new order);
      - all on qudi-core 1.7 and 1.8.

#### Changed

- `logic/roi_logic.py` (2026-10-14): new `get_stage_velocity(axes=None)`
  (wraps the stage's `get_velocity`). `set_stage_velocity` returns a bool:
  True when the stage accepted the command (interface code 0), otherwise an
  error is logged and False returned.

- `logic/roi_logic.py` (2026-10-13): **`move_stage` skips the axes given as
  `None`**. Only the non-None entries of `(x, y, z)` are sent (z only if the
  z axis is a stage axis), so a z-only move `(None, None, z)` never commands
  x / y: no serial time on them (~24 ms per plane on the OPM) and no lateral
  correction / anti-backlash motion. If nothing would be sent (all `None`, or
  only z on a 2-axis stage) the stage is not called, an error is logged and
  `False` is returned (before: z silently ignored, `True`). `sigStageMoved`
  still carries a full `(x, y, z)`: for a partial move the missing axes are
  read from `stage_position` (one extra query). Full positions, `go_to_roi`
  and `go_to_roi_xy` behave exactly as before.

### Pipetting robot

#### Added

- Added a generic pipetting-robot interfuse based on
  `MultiAxisStageInterface`.
- Added support for Cartesian and polar robot geometries.
- Added configurable robot axis roles.
- Added validation of the robot axes and their movement limits.
- Added configurable tube-grid geometry and tube-position mapping.
- Added a configurable safe Z position.
- Added safe robot parking, with Z moved to the safety position before
  horizontal movements.
- Added optional automatic parking when the module is deactivated.
- Added safe axis calibration, with the Z axis calibrated before the
  horizontal axes.
- Added support for different stage backends, including PI, ASI MS2000,
  and dummy stages.

#### Changed

- Separated generic multi-axis stage operations from robot-specific
  operations.
- Moved tube-grid geometry, parking, and robot safety behavior into the
  pipetting-robot interfuse.
- Updated positioning logic and GUI connections to use the new pipetting
  robot interface.

### DAQ

#### Added

- Added a generic DAQ interface based on named analog and digital channels.
- Added support for the MCC USB-3104 DAQ on Linux using `uldaq`.
- Added support for configurable analog-output ranges.
- Added a dummy DAQ module for development and testing without connected
  hardware.
- Added a generic DAQ-controlled pump module.
- Added support for controlling several pumps from the same DAQ by creating
  separate pump-module instances connected to different named DAQ channels.

#### Changed

- Replaced vendor-specific DAQ task handling in higher-level modules with
  named DAQ channels.
- Moved DAQ channel registration and vendor-specific channel setup into the
  hardware modules.
- Generalized the DAQ pump controller so that the hardware module is not tied
  specifically to rinsing or fluidics applications.
- Completed the MCC driver's `DaqInterface` implementation for named AO, AI
  (on devices that provide AI), DO, and DI channels. MCC digital lines are
  configured individually by bit, and each output is driven low immediately
  after it is configured as an output. The USB-3104 API does not support
  preloading the output latch before direction changes.
- Aligned `DaqInterface.write_to_ao_channel`'s optional range argument with the
  NI and dummy DAQ implementations, and clarified the digital read/write
  contracts. The named AO methods used by the pump and laser interfuses remain
  unchanged.
- Added method docstrings throughout `Measurement_Computing_daq.py`, including
  channel configuration formats, validation errors, low-level and named I/O
  behavior, immediate DI sampling, and the timing of digital output pulses.
- Split the ZEN DAQ trigger interfuse into `DaqTriggerOutput` and
  `DaqTriggerInput`. Their options (`output_trigger_task` and
  `input_trigger_task`) identify named tasks from the DAQ's configured DO/DI
  mappings. Output pulses use the configured pulse width and return with the
  line low; input sampling remains nonblocking so task-level polling retains
  timeout and interruption handling. The former `DaqTriggerSync` interface and
  implementation remain available for compatibility.
- Added `TriggerOutputInterface` and `TriggerInputInterface`, updated the SD ROI
  hardware interfaces and added `TriggerLogic`. The logic uses optional
  connector lists, indexes connected trigger modules by their Qudi module names,
  and forwards `send_trigger()` / `is_triggered()` calls. With exactly one
  trigger of a direction, its name may be omitted; an absent or ambiguous
  requested connection raises a descriptive error.
- Updated the SD ROI task to connect to `TriggerLogic` rather than directly to
  trigger hardware, and updated `Spinning_disk_config.cfg` to wire the logic to
  output, completion-input, and ready-input modules while preserving its DAQ
  channel assignments.

#### Fixed

- Removed the unsupported `set_port_initial_output_val` call from MCC DIO
  initialization; USB-3100 devices expose per-bit direction and bit I/O, but
  not that initial-output configuration operation.
- Fixed DAQ channel-range parsing when ranges were provided using different
  configuration formats.
- Fixed handling of MCC analog-output channels that share the same DAQ
  subsystem object.
- Fixed initialization and cleanup of DAQ channel information.

### Galvo

#### Added

- `interface/galvo_interface.py`, `hardware/interfuse_hardware/daq_galvo_controller.py`,
  `logic/galvo_logic.py` (2026-10-12): control of the OPM beam-sweep galvo
  mirror, driven by one analog output of the DAQ (AO1 of `nidaq_6738`,
  tested by hand so far but not controlled by any code). Standard hardware →
  logic chain modelled on the DAQ pump; hardware + logic + config only (no
  GUI, no task yet).
  - `GalvoInterface`: `set_voltage`, `get_voltage` (last value written - an
    AO cannot be read back), `get_limits`, `get_rest_voltage`, `go_to_rest`;
    all in V.
  - `DaqGalvoController`: GalvoInterface over one named DAQ AO task
    (`write_named_ao`). Options `output_task` (required), `min_voltage` /
    `max_voltage` (default -5 / 5 V), `rest_voltage` (default 0 V).
    Activation checks `min < max`, `min <= rest <= max`, that the limits fit
    inside the DAQ task's own range and that the task exists - any
    inconsistency stops activation with an error naming the option and
    values (raised, so qudi logs it and leaves the module deactivated) -
    then moves the galvo to rest; deactivation moves it to rest. At run time
    errors follow the qudi convention - logged, not raised: `set_voltage` /
    `go_to_rest` return `True` on success and, for a voltage outside the
    limits, a non-number or a failed DAQ write, log an error, write nothing
    and return `False`. Write + stored value are protected by a mutex (task
    and GUI threads).
  - `GalvoLogic`: delegates to the hardware and returns its `True`/`False`,
    emits `sigVoltageChanged` after each successful write only, moves the
    galvo to rest on deactivation. A task using it must check the return
    value and stop if it is `False`.
  - `OPM_config.cfg`: AO task `galvo: ['/Dev1/AO1', [-5, 5]]` on
    `nidaq_6738`, hardware `galvo` and logic `galvo_logic`.
    `dummy_config.cfg`: the same on `dummy_daq` (AO task on `/Dev1/AO5`).
  - Verified against `qudi-core==1.7.0` and 1.8.0 with the real `DummyDaq`,
    modules built and activated the way qudi does (47/47 checks):
    activation writes the rest voltage; `set_voltage(2.5)` writes 2.5,
    returns `True` and `get_voltage()` returns it; 6, -5.01, 5.000001 V, a
    string and `None` return `False` with an error logged, no exception and
    nothing written; a failing DAQ write returns `False` with the DAQ error
    logged and the stored value unchanged; rest outside the limits,
    `min >= max`, limits wider than the DAQ task range, an unknown
    `output_task` and a failing DAQ at activation each leave the module
    deactivated with a clear message; deactivation writes the rest voltage,
    and with a failing DAQ it logs the error without raising; the logic
    returns the same `True`/`False` and emits `sigVoltageChanged` once per
    successful write and not on a refused one; concurrent writers keep the
    stored value consistent. Both configs pass qudi-core's config validation on both
    versions, and the dummy-config entries run end to end. Still to be
    checked by JB on the OPM.

### Bright-field

#### Added

- `interface/brightfield_interface.py`, `logic/brightfield_logic.py`
  (2026-10-15): bright-field LED control, so that the BF controls of the
  basic imaging GUI (optional `brightfield` connector) appear when the logic
  is connected.
  - `BrightfieldInterface`: one abstract method `led_control(intensity)`
    returning `True`/`False` (intensity in percent, clamped by the hardware).
  - `Tiger` (`tiger_ASI.py`) and `MS2000` (`MS2000_ASI.py`) now also derive
    from `BrightfieldInterface` (second base, after
    `MultiAxisStageInterface`). No other driver change: the LED command,
    the 0-99 % clamp and the `LED connected` gate are unchanged.
  - `BrightfieldLogic` (API used by the GUI and the RAMM tasks): `enabled` (read-only)
    and the stored `intensity`; `led_control(intensity)` stores the value,
    sends it and sets `enabled`; `led_off()` sends 0, clears `enabled` and
    emits `sigBrightfieldStopped`; `update_intensity(value)` stores the value
    and sends it only while the LED is on; `stop_brightfield_output()`
    switches the LED off if it is on (task preparation); the LED is
    switched off on deactivation. A command refused by the hardware logs an
    error and returns `False` (a refused switch-on emits
    `sigBrightfieldStopped` so the GUI button is reset). GUI buttons are
    disabled during tasks by `disable_laser_actions()`, as before.
  - `OPM_config.cfg`: logic `brightfield_logic` connected to `tiger`;
    `basic_imaging` connects `brightfield: 'brightfield_logic'`. RAMM and
    spinning-disk configs unchanged.

#### Fixed

- Basic imaging GUI:
  - `sigBFOn` is `Signal(float)`: the BF spinbox value was truncated to an
    int (37.5 -> 37). The BF spinbox range is now 0-99 (hardware range).
  - Closing the window really switches the lasers off: the close handler
    called `laser_logic.voltage_off()` (does not exist) behind a test of
    `laser_logic.enabled` (never updated, so always `False`). It now calls
    `set_laser_disabled()` when `laser_enabled` is `True` or the laser
    button is checked, then resets the button.
- Verified offscreen with `qudi-core==1.7.0` and 1.8.0 (43/43 checks): real
  `BasicImagingGUI`, `LaserControlLogic` and `BrightfieldLogic` with fake
  hardware, plus the real `Tiger` / `MS2000` drivers on a fake serial port.
  BF button and spinbox shown; on / intensity change / off reach
  `led_control` with 37.5, 50, 99 and 0; a change while off is stored, not
  sent; closing the window switches LED and lasers off (also lasers enabled
  from the logic only); without the brightfield connection the BF controls
  are absent and the GUI works; Tiger / MS2000 still send
  `<card>LED X=<0-99>? `; `OPM_config.cfg` passes the qudi-core config
  validator. The same test on the previous GUI fails 9 checks (lasers left
  on at close, intensity truncated).

### Lasers

#### Fixed

- `LaserControlLogic.stop_laser_output()` (2026-10-16) never switched the
  lasers off: it tested `self.enabled` (set to `False` in `on_activate()`
  and never updated; the state is `_enabled`, exposed by `laser_enabled`)
  and called `self.voltage_off()`, which does not exist. It now calls
  `set_laser_disabled()` and emits `sigLaserStopped` when `laser_enabled` is
  `True`, and does nothing when the lasers are already off. The stale
  `self.enabled` attribute is removed.
- `BasicImagingGUI`: the laser button state at start-up reads
  `laser_logic.laser_enabled` (was the stale `enabled`, so the button stayed
  unchecked when the lasers were already on).
- Remaining uses, in tasks not migrated yet and left unchanged:
  `tasks/legacy/HiM_imaging_SD.py` calls `voltage_off()` (line 700);
  `tasks/legacy/HiM_imaging_RAMM.py`, `HiM_imaging_SD.py` and
  `ROI_multicolour_imaging_RAMM.py` call `stop_laser_output()` (now working).
- Verified offscreen with `qudi-core==1.7.0` and 1.8.0 (11/11 checks, real
  `LaserControlLogic` and `BasicImagingGUI`, fake laser hardware): lasers on
  -> `stop_laser_output()` -> `laser_enabled` `False`, `disable_all_lines`
  called once, `sigLaserStopped` emitted once; lasers off -> no hardware
  call, no signal; the GUI opens with the laser button matching
  `laser_enabled` (off and on) and resets it on `sigLaserStopped`. The same
  test on the previous code fails 6 checks. Bright-field GUI test
  unchanged (43/43).

### Basic imaging GUI

#### Fixed

- Task lock of the camera and laser controls (2026-10-16). During a task the
  controls became clickable again after the first image: every snap
  (`sigAcquisitionFinished` -> `acquisition_finished()`) and every
  `sigVideoFinished` called `enable_camera_toolbuttons()`. Some controls were
  never locked.
  - Two flags, changed only by the logic lock signals: `_camera_locked`
    (`sigDisableCameraActions` / `sigEnableCameraActions`, now connected to
    the new slots `lock_camera_actions()` / `unlock_camera_actions()`) and
    `_laser_locked` (set in `disable_laser_toolbuttons()` /
    `enable_laser_toolbuttons()`, still the slots of `sigDisableLaserActions`
    / `sigEnableLaserActions`). Filter-wheel lock unchanged.
  - While `_camera_locked`, `enable_camera_toolbuttons()` (end of a snap,
    `sigVideoFinished`, save dialog cancelled, end / abort of a saved video)
    only resets the checked states and enables nothing; stopping live does
    not re-enable Snap. Locked: Snap, Live, Save last image, Save video,
    Quickstart video, Set / reset sensor region, Reuse last sensor ROI,
    Camera settings, Piezo settings and the camera combobox
    (`_camera_switch_allowed()` returns `False`); a rubber-band selection on
    the image is ignored.
  - While `_laser_locked`: Laser on, Zero all, every laser intensity spinbox
    (also after a filter change) and, with a brightfield logic, the
    brightfield button and spinbox.
  - On unlock each control gets its normal state back: Snap disabled while
    live runs, Reuse last sensor ROI only if a previous ROI exists, camera
    combobox from `_camera_switch_allowed()`, laser spinboxes from the
    current filter.
  - Display-only controls (image rotation, contrast, dock views) stay
    available. The Abort button keeps its previous behaviour (enabled by
    `disable_camera_toolbuttons()`).
- Verified offscreen with `qudi-core==1.7.0` and 1.8.0 (33/33 checks): real
  `BasicImagingGUI`, fake camera logic with the same signals as
  `CameraLogic` (names and signatures checked), real `LaserControlLogic`
  and `BrightfieldLogic` on fake hardware. Without a lock, snap and live
  behave as before. Locked: every listed control stays disabled after 3x
  `sigAcquisitionFinished`, 3x `sigVideoFinished`, a live stop / start from
  the logic and a cancelled save dialog; a rubber-band selection and a
  camera switch do not reach the camera logic; display controls stay
  enabled. Unlock with live running and a previous ROI, then with live off
  and no ROI: Snap, Reuse last sensor ROI, the camera combobox and the
  laser spinboxes get their normal states. The same test on the previous
  GUI fails 8 checks. Bright-field (43/43) and laser-stop (11/11) tests
  unchanged.

### Fluidics

#### Added

- `hardware/interfuse_hardware/dummy_flow_sensor.py` (2026-10-15):
  `DummyFlowSensor` (`FlowSensorInterface`), same options and return format
  as `FluigentFlowSensor` (`sensor_channel_IDs`, `unit`; `get_flowrate` ->
  `{channel: float}`, `get_sensor_unit` -> `{channel: str}`). Optional
  connector `pump` (`PumpInterface`): flow = `flow_per_unit` (default 100,
  sensor unit per pump output unit) * pump output + gaussian noise
  (`noise_std`, default 5), never negative; without a pump `mean_flow`
  (default 200) + noise. A requested channel that is not configured is
  logged as an error and left out (no exception).
- `dummy_config.cfg`: the dummy fluidics setup now mirrors the spinning-disk
  one, with only the flow sensor simulated:
  - AO task `fluidics_pump` (`/Dev1/AO6`, [0, 10] V) on `dummy_daq`;
    `fluidics_pump` (`DaqPumpController`, voltage 0-3 V);
  - `rinsing_pump` updated to the current `DaqPumpController` options
    (`kind`, `unit`, `minimum`, `maximum`; `stop_voltage` /
    `rinsing_voltage` removed);
  - `dummy_flow_sensor` connected to `fluidics_pump`;
  - `fluidics_flow_logic` connects `flow_sensor`, `fluidics_pump`,
    `rinsing_pump` and `valve_logic` (`flowboard` removed; it no longer
    matched the logic's connectors). `pid_output_max: 3` (pump maximum);
    `p_gain` / `i_gain` halved (0.0025 / 0.005): with 100 µl/min per V the
    spinning-disk gains put the 1 s regulation loop at the edge of
    stability (sustained oscillation between ~30 and ~250 µl/min at a
    150 µl/min setpoint);
  - `fluidics_gui` connect keys corrected to the GUI connector names
    (`fluidics_logic`, `pipetting_robot_logic`, as in the spinning-disk
    config); with the previous keys the GUI could not be connected.
  - `dummy_flowboard` kept but no longer connected; task-runner entry
    `dummy_fluidics` (`dummy_fluidics_task.TestTask`) removed from the config
    (the file `tasks/dummy_fluidics_task.py` is kept).
- Verified with `qudi-core==1.7.0` and 1.8.0, every module created from its
  `dummy_config.cfg` entry (20/20 checks): `fluidics_flow_logic`, the
  fluidics GUI and the `fluidics_dummy` task activate without error; a
  pressure set in the GUI reaches the pump and the measured flow follows
  (1 V -> ~100, 2.5 V -> ~250, 0 V -> ~2 µl/min); regulation at 150 µl/min
  settles at ~150 µl/min (sd 4-7) at ~1.5 V within ~8 s; a 60 µl volume
  measurement reaches its target; the fluidics dummy task runs buffer /
  probe / incubation / buffer to the end (~20-23 µl per injection) and ends
  with pressure 0, valves c=1 b=1 a=1 and the GUIs unlocked. The config
  passes the qudi-core validator on both versions.

- Added a shared Fluigent SDK hardware module responsible for SDK
  initialization, hardware discovery, and SDK shutdown.
- Added a separate Fluigent pump module.
- Added a separate Fluigent flow-sensor module.
- Added generic `PumpInterface` and `FlowSensorInterface` interfaces.
- Added support for using either a Fluigent pressure controller or a
  DAQ-controlled pump with a Fluigent flow sensor.
- Added separate connections for:
  - the main fluidics pump;
  - the rinsing pump;
  - the flow sensor.

#### Changed

- Split the previous combined `FluigentFlowboard` module into independent pump
  and flow-sensor responsibilities.
- Updated the fluidics logic so that it no longer expects one hardware module
  to provide both pump control and flow measurement.
- Kept PID flow regulation in the fluidics logic while allowing its output to
  control different pump implementations.
- Changed the rinsing pump from an application-specific hardware module to a
  generic pump controlled by the fluidics logic.
- Updated configuration files to use the new pump and flow-sensor connectors.

#### Fixed

- Pump output limits (2026-10-19): the pump's own `minimum` / `maximum`
  (hardware config) are the only output limits. Before, the flow logic used
  its own `pid_output_min` / `pid_output_max`. On the spinning disk these
  were 0-15 for a 0-3 V pump, so the pressure regulation could ask for 15 V.
  With the code before the change, `dummy_config` and `pid_output_max: 15`,
  a 2000 µl/min target asked the DAQ for 14.98 V on the first step.
  - `hardware/interfuse_hardware/daq_pump_controller.py`, `set_output()`:
    - The requested voltage is clamped to [minimum, maximum] before it is
      written to the DAQ; the clamped value is stored and reported by
      `get_output()`.
    - Logging: a warning on the transition into "out of range", e.g.
      "Requested pump output 5 V is outside [0, 3] V - 3 V written. Further
      out-of-range requests are clamped without a new warning.", and one
      info line when requests are back in range.
  - `hardware/interfuse_hardware/fluigent_pump.py`: unchanged. Its
    `set_output()` already enforces the configured limits: a setpoint
    outside [minimum, maximum] raises `ValueError` and nothing is sent to
    the SDK.
  - `logic/fluidics_flow_logic.py`:
    - The `pid_output_min` / `pid_output_max` ConfigOptions are removed.
    - `init_pid()` sets `pid.output_limits` from
      `fluidics_pump.get_constraints()` (`minimum`, `maximum`).
    - A config still containing one of the options activates normally, with
      one warning at activation, e.g. "Config option(s) pid_output_min,
      pid_output_max ignored: the pressure regulation uses the fluidics pump
      limits [0, 3] V - remove the option(s) from the config."
    - Class docstring and config example updated.
  - Configs:
    - `pid_output_min` / `pid_output_max` removed from
      `Spinning_disk_config.cfg`, `RAMM_config.cfg` and `dummy_config.cfg`.
    - `RAMM_config.cfg`: `fluigent_pump` `maximum: 15.0` (previously 50.0;
      maximum pressure used for injections, mbar), so the RAMM regulation
      keeps its 15 mbar cap.
    - SD and dummy: `fluidics_pump` maximum stays 3.0 V.
  - Test (offscreen, `dummy_config.cfg` modules; qudi-core 1.7.0 and 1.8.0):
    15/15.
    - `init_pid()` limits (0, 3). The regulation toward an unreachable
      2000 µl/min target saturates at exactly 3 V and never goes above it,
      with no pump warning.
    - `set_pressure(5)`: the DAQ is written with 3.0 V, `get_output()`
      reports 3.0, and there is one warning. 6 / 7.5 / 5 give no new
      warning, 1 V gives one info line, then -2 / 4 give 0 / 3 V and one new
      warning.
    - A config with `pid_output_min` / `pid_output_max` activates with one
      warning and is still limited to 3 V; a config without them gives no
      warning.
    - RAMM-like (`FluigentPump` 0-15 mbar from `RAMM_config.cfg`, fake SDK):
      PID limits (0, 15) and the regulation saturates at 15.0 mbar.
  - Not changed: the flow logic keeps the requested value as its pressure
    setpoint (`sigUpdatePressureSetpoint`), so the Fluidics GUI spin box
    still shows 5 after `set_pressure(5)` while the pump reports 3.

- Fixed Fluigent channel normalization and configured-channel validation.
- Fixed hardware connector initialization in the fluidics logic.
- Fixed cleanup of Fluigent adapter references during deactivation.
- Fixed the valve-combobox callback so that both the valve number and selected
  position are passed correctly.

### Injections configurator

#### Added

- Probe needle mode (2026-10-15): records how the needle behaves when the
  probe valve is used several times in one sequence.
  - `injections_gui.py`: `probe_handling_comboBox` (with
    `needle_handling_Label`, both in `ui_injection_setup.ui`) lists
    "Move to the next tube" (`'next'`, default) and "Stay in the same tube"
    (`'same'`); the code is stored as item data and sent to the logic on
    every selection change (`sigProbeNeedleModeChanged` ->
    `set_probe_needle_mode`). Tooltip: "When the probe valve is used several
    times in the sequence: move the needle to the next tube (tube + 1) for
    each new probe injection, or keep it in the same tube."
  - `injections_configurator_logic.py`: `probe_needle_mode` (default
    `'next'`, valid values `'next'` / `'same'`); the setter and
    `set_probe_needle_mode()` reject any other value with `log.error` and
    return `False`. `save_injections()` writes the top-level key
    `probe_needle_mode` next to `buffer`, `probes`, `hybridization list` and
    `photobleaching list`. `load_injections()` reads it: a missing key gives
    `'next'` (files written before the key existed), an invalid value logs an
    error and falls back to `'next'`; `sigProbeNeedleModeChanged` updates the
    combobox (signals blocked, so the value is not sent back).
    `check_injection_sequence_consistency()` unchanged. The Hi-M tasks read
    the injection file key by key, so the new key does not affect them; they
    do not use the mode yet.
  - Verified offscreen with `qudi-core==1.7.0` and 1.8.0 (21/21 checks): real
    `InjectionsLogic` + `InjectionsGUI` with fake valve / robot logic; entries
    and order, default `'next'`, tooltip, GUI -> logic in both directions,
    setter rejection, saved file contains `probe_needle_mode`, reload of a
    `'same'` file selects "Stay in the same tube", an old file without the
    key selects "Move to the next tube" without any warning, an invalid value
    logs one error and falls back to `'next'`, an incomplete file leaves the
    mode unchanged.

### Fluidics task

#### Added

- `tasks/fluidics.py` (2026-10-15): runs the hybridization list of an
  injections file with the valves, the flow control and the pipetting robot.
  - `FluidicsTaskBase(ModuleTask)`, connectors `valve_logic`, `flow_logic`,
    `robot_logic`; options `user_config_path` (experiment YAML, key
    `injections_path`) and `probe_valve_number` (both required). Setup values
    are class attributes set by the subclasses: `start_`, `needle_move_`,
    `needle_moved_`, `incubation_`, `incubation_end_` and
    `cleanup_valve_positions` (applied in the given order); shared
    `volume_poll_interval_s` 1 s, `robot_timeout_s` 120 s,
    `injection_timeout_factor` 3, `injection_timeout_margin_s` 60 s,
    `incubation_log_interval_s` 30 s.
  - Sequence: read the experiment YAML and the injections file (buffer,
    probes, hybridization list, `probe_needle_mode`, missing -> `'next'`);
    validate without any hardware call and report every problem in one error
    (unknown product, volume / flowrate <= 0, negative incubation time, probe
    valve used without probes or without robot origin, invalid needle mode,
    too many tubes for the robot, valve addresses / positions not on the
    valves); plan the needle tube of each probe injection (lowest probe tube,
    then +1 per injection in `'next'`, always the first tube in `'same'`);
    log the plan; lock the valve, flow-control and robot GUIs; needle to the
    first tube; start positions; then each step: injection (valve `a` to the
    product, needle move if needed, pressure 0, PID regulation, volume count,
    poll until reached with an interrupt check every 0.1 s and a timeout of
    factor * volume / flowrate (min -> s) + margin raising "volume not reached
    - check the line", stop regulation, 1 s, pressure 0, injected volume
    logged) or incubation (incubation positions, interruptible wait with
    progress logged, end positions). Returns
    `{steps_done, steps_total, probe_needle_mode, tubes_used}`.
  - Needle move: needle-move positions, `start_move_to_target`, wait while
    `moving` (interruptible, `robot_timeout_s`), check the arrival at the
    tube (`sigStageMovedToTarget`), robot GUI locked again (the fluidics GUI
    re-enables its robot buttons on arrival; the lock is sent from the arrival
    signal itself, so the buttons never show as enabled), needle-moved
    positions.
  - Every valve move is checked: a position not reached (or an exception)
    raises naming the valve and the position.
  - `_cleanup`: stop the regulation and the volume count, pressure 0,
    `cleanup_valve_positions` one by one, unlock the three GUIs; each step in
    its own try/except (`log.error`, never raises). A needle move in progress
    is left to finish.
  - Subclasses: `FluidicsRAMMTask` (start b=2 c=2, syringe valve c closed
    around needle moves and incubations, cleanup c=1 b=1 a=1),
    `FluidicsSDTask` (start b=1, cleanup b=1 a=1), `FluidicsDummyTask`
    (RAMM layout, for `dummy_config.cfg`).
- `FluidicsValveLogic`: `sigDisableValveActions` / `sigEnableValveActions`,
  `disable_valve_positioning()` / `enable_valve_positioning()`, connected in
  `fluidics_gui.py` to the existing GUI slots (same pattern as the flow logic).
- Configs: `fluidics_dummy` task in `dummy_config.cfg`
  (`probe_valve_number: 7`); commented `fluidics` entries (path TO FILL) in
  `RAMM_config.cfg` (7) and `Spinning_disk_config.cfg` (3). Example
  injections file
  `custom_config/custom_experiments_config/dummy/fluidics_test_injections.yml`.
- Verified with `qudi-core==1.7.0` and 1.8.0 (60/60 checks), offscreen, the
  task in its own thread and the logic in the main event loop: real
  `DummyValve`, `DummyMultiAxisStage` + `PipettingRobot`, valve / flow /
  robot logic and `FluidicsGUI`; pump and flow sensor from test modules with
  the dummy flowboard behaviour (~200 µl/min). Full run (~75 s): mode
  `'next'` uses tubes 1 then 2, `'same'` tube 1 only; exact valve sequence;
  4 injections of >= 20 µl; pressure 0, valves c=1 b=1 a=1 and GUIs unlocked
  at the end; robot buttons never seen enabled during the run (sampled
  every 20 ms). Interrupt during an injection and during an incubation:
  cleanup starts ~0.1 s later. Unknown product + missing origin (+ bad
  volume and time): one error listing the 4 problems, no hardware call.
  Missing options, experiment file or injections file, refused valve
  position and injection timeout each stop the task with a clear message.

#### Changed

- Fluidics steps moved to a shared helper (2026-10-16), so that the Hi-M task
  can use the same code. Pure refactor: the fluidics task behaves as before.
  - New `tasks/common/fluidics_steps.py` (+ empty `tasks/common/__init__.py`):
    `FluidicsStepsMixin` with the valve-layout and timing class attributes,
    the injections-file reading and validation (`_read_yaml`,
    `_read_injections`, `_validate`, `_check_valve_positions`, `_is_number`)
    and the step methods (`_inject`, `_incubate`, `_move_needle`,
    `_set_valves`, `_set_valve`, `_interruptible_sleep`, `_describe`). No
    connector, no `_setup` / `_run` / `_cleanup`; it uses `self._valve`,
    `self._flow`, `self._robot` and the step state (`_needle_mode`,
    `_tubes_used`, `_arrival_slot`, `_needle_arrived_at`) set by the task.
  - Moved unchanged (identical AST), except: `_read_injections(path,
    list_key='hybridization list')` and `_validate(...,
    list_name='hybridization list')` take the list to read / name in the
    messages, so a caller can also use 'photobleaching list'; the defaults
    give the previous behaviour and messages.
  - `fluidics.py`: `FluidicsTaskBase(FluidicsStepsMixin, ModuleTask)` keeps
    the connectors, the options, `_setup` / `_run` / `_cleanup`, the option
    checks (`_check_options`, `_read_injections_path`) and `_log_plan`;
    subclasses unchanged. Task-runner options, attribute values and
    connectors of the four classes identical before / after.
- Verified on `qudi-core==1.7.0` and 1.8.0 with the `fluidics_dummy` task
  built from `dummy_config.cfg` (modes `'next'` and `'same'`, interrupt
  during the second injection), recorded before and after the change: the
  logic calls of the task (valve, flow, robot; 50 / 46 / 30), the valve and
  stage hardware commands (21 / 16 / 12), the task log lines (18 / 17 / 12),
  results, errors and end states are identical; the only differences are
  the measured volumes and durations in "µl injected" lines (flow-sensor
  noise and timing, which also differ between two runs of the same code).
  The fluidics task test passes 60/60 on both versions.
- Needle position not defined (2026-10-16): when the sequence injects from
  the probe valve and the robot origin (needle position 1) is not set, the
  task no longer stops with a validation error. It logs a warning and shows a
  non-modal warning box: "The needle position needs to be initialised first.
  Please do it in the Fluidics GUI ("Set position 1"). The task is aborted for
  now." It then ends without an exception and before any hardware call or
  GUI lock (result `{'aborted': 'needle position not initialised',
  'steps_done': 0}`).
  - `fluidics_steps.py`: `_needle_position_missing(buffer_valves, step_list,
    probe_valve)`, `_warn_needle_position()`, and the private constant
    `_NEEDLE_POSITION_MESSAGE` (not a task-runner option). The module function
    `show_warning_popup(title, text)` shows the box in the GUI thread, through
    a QObject living in the application thread and a queued signal, so it can
    be called from the task thread. It returns False and shows nothing when
    there is no QApplication. The box is kept referenced until it is closed.
  - `fluidics.py` `_run`: the check runs after reading the injections file,
    before `_validate`. The origin line in `_validate` stays as a fallback.
    Sequences without a probe injection still run without an origin.
  - Test (1.7.0 and 1.8.0): fluidics task test 68/68. The former "unknown
    product + missing origin" case now runs with the origin set (3 problems).
    New checks cover the warning log, the absence of an error log, no logic
    call, one non-modal box created in the GUI thread, the GUIs left enabled,
    and a buffers-only run without origin.

#### Fixed

- Probe valve read from the injections file only (2026-11-02), fluidics and
  Hi-M tasks. The probe valve used to be set in two places that could
  disagree: the injections configurator option `probe_valve_outlet` (written
  into every injections file as the buffer entry 'Probe' -> outlet) and the
  task option `probe_valve_number`. With 7 in the configurator and 3 in the
  task, 'Probe' was injected from valve 7 but not recognised as a probe
  injection, and the needle was never moved.
  - `logic/injections_configurator_logic.py`: module constant
    `PROBE_BUFFER_NAME = 'Probe'` (used for the default buffer entry and the
    product list). Docstring of `probe_valve_outlet`: the outlet of the
    buffer valve connected to the probe needle on this setup; the tasks read
    it from the injections files written with it. The class config example
    now uses the option name `probe_valve_outlet`.
  - `tasks/common/fluidics_steps.py`: `_probe_valve_of(buffer_valves)`
    returns the outlet of the `PROBE_BUFFER_NAME` entry, or None without
    such an entry. That value is what goes to `_needle_position_missing`,
    `_validate` and `_check_valve_positions`. None means no probe injection:
    every step is a buffer step, there is no needle move and no robot origin
    is needed.
  - `fluidics.py` / `him.py`:
    - option `probe_valve_number` and its check removed; `_check_options`
      only checks `user_config_path`;
    - the class attribute is kept, so a config still setting it loads; it is
      ignored, with one warning at the start of the task giving the value
      used ("Task option probe_valve_number (3) is ignored - the probe valve
      is read from the injections file. Probe valve used: 7 (Probe
      entry). ...");
    - config examples in the docstrings updated.
  - Plan logged before any hardware call:
    - "Probe valve: <v> (from <injections file>) - <n> probe injection(s)
      in the hybridization list", or "No Probe entry in the injections
      file - buffer injections only";
    - one line per step, e.g. "step 2/6: inject Probe (valve 7, tube 1),
      ...".
    - Hi-M: the hybridization steps of the first cycle in full, one line per
      further cycle with its tubes, then "photobleaching: <n> step(s),
      buffer valve only". The Hi-M plan used to be logged after the GUI
      lock / stage velocity change; it now comes before them.
  - Hi-M: the needle is moved, and the robot origin required, only when the
    hybridization list has probe injections (as in the fluidics task). If the
    injections file cannot be read, the task stops with that error instead
    of the needle-position warning.
  - Configs:
    - `probe_valve_number` removed from the task entries (commented or not)
      of `Spinning_disk_config.cfg`, `RAMM_config.cfg` and
      `dummy_config.cfg`;
    - `Spinning_disk_config.cfg`: injections configurator
      `probe_valve_outlet: 3` (was 7).
  - Tests (dummy setup, qudi-core 1.7.0 and 1.8.0). Fluidics task: new test
    27/27, with injections files written by the injections configurator
    logic:
    - Probe on 7: plan with valve 7 and tubes 1, 2, 3; needle moves 1, 2, 3
      ('next'); 'Probe' steps on valve a = 7.
    - The same sequence re-saved with Probe on 3: valve 3, same needle moves.
    - 'same' mode: one tube.
    - No Probe entry, buffers only, no robot origin: runs, plan "buffer
      injections only", no needle move.
    - Option still set (3, file on 7): one warning, runs on valve 7 with the
      needle moves.
  - Tests, Hi-M dummy task: new test 20/20 with the same behaviour:
    - per cycle tubes 1, 2 then 4, 5 ('next'), 1 then 4 ('same');
    - valve 7 / 3 from the file;
    - buffers only without origin: no needle move;
    - one warning when the option is set;
    - plan before the first hardware call;
    - cleanup end state.
  - Regression: the existing fluidics task and Hi-M tests also pass,
    adapted only where they checked the removed option or the old
    plan-line format: fluidics task test 66/66 (the "missing
    probe_valve_number" case removed), Hi-M test 40/40.

### Task runner

#### Added

- Task parameter hints (2026-10-19): the Task Runner shows what a task's call
  parameters expect.
  - A task may declare the class attribute `parameter_hints = {parameter
    name: short hint}`. Tasks without it are unchanged: same editors, no
    tooltip, no placeholder, same size.
  - `gui/task_runner/taskwidget.py`, `__create_parameter_editor_widgets`:
    for a parameter with a hint, the hint becomes the tooltip of the label
    and of the editor and, for a text field (`QLineEdit`), its placeholder
    text, shown in grey while the field is empty. No layout change: same
    widget size hint as before.
  - `tasks/roi_multicolour_scan.py`: `RoiScanTaskBase.parameter_hints =
    {'start_roi': 'ROI name, e.g. ROI_005 (empty = first ROI)'}`.
  - `start_roi` now accepts only `''` (first ROI) or a ROI name of the
    loaded list. The 1-based position option is removed.
    - Any other value, `'5'` included, raises before any hardware call, e.g.
      "start_roi '5' is not valid: expected a ROI name of the list, from
      ROI_000 to ROI_005 (6 ROIs), or empty for the first ROI".
    - Docstrings updated.
  - `parameter_hints` is a public, non-callable class attribute, so the task
    runner also accepts it as a task option, like `start_warning` /
    `end_warning`.
  - Test (offscreen; qudi-core 1.7.0 and 1.8.0): 29/29.
    - The `start_roi` field of `RoiScanDummyTask` is a `QLineEdit` showing
      the grey hint while empty. Its tooltip appears on hover, on the field
      and on its label. A typed `ROI_005` replaces the hint and is returned
      as the parameter.
    - A task without `parameter_hints` (a text and a number parameter) is
      displayed exactly as with the previous `taskwidget.py`.
    - With the dummy ROI list (ROI_000 to ROI_005):
      - `'5'`, `'1'`, `'0'`, `'99'`, `'ROI_999'` and `'roi_005'` raise before
        any stage move, data folder or hardware call.
      - `'ROI_005'` scans ROI_005 only, `' ROI_002 '` scans ROI_002 to
        ROI_005, and `''` scans all 6 ROIs, as before.
      - Interrupt, spinning-disk ZEN loop count and calls identical to the
        previous version for `''`: unchanged.

- Task progress in the Task Runner window (2026-10-16): under each running
  task, a line shows what the task is doing now, e.g. "2/5 - Injecting WB -
  120/200 µl" or "3/5 - Incubating - 4:30 left". Only tasks deriving from
  `ProgressModuleTask` report progress; the other tasks behave and display
  as before.
  - New `tasks/common/progress.py`: `ProgressModuleTask(ModuleTask)` with
    `sigProgress(step, text)` and `progress_interval_s = 1.0` (a task-runner
    option, like any public class attribute).
    - `_report_progress(step, text, log=True)` emits now and logs
      "<step> - <text>". Pass `log=False` when the caller already logs the
      same information.
    - `_report_live(step, text)` emits at most once every
      `progress_interval_s` and logs nothing; an update that comes too early
      is dropped, not queued.
    - The only value kept is the time of the last emission.
  - `logic/taskrunner_logic.py`: `sigTaskProgress(name, step, text)`.
    - A task that has `sigProgress` gets it connected (queued) to a callback
      that emits `sigTaskProgress`. It is disconnected with `sigFinished` /
      `sigStateChanged` when the task finishes.
    - Tasks without `sigProgress` are unchanged.
  - `gui/task_runner/task_runner_gui.py`:
    - `sigTaskProgress` is connected (queued) to `TaskMainWindow.task_progress`.
    - It is disconnected in `on_deactivate` with the other signals.
  - `gui/task_runner/main_window.py`: `task_progress(name, step, text)`
    forwards to the task's widget (unknown names ignored).
  - `gui/task_runner/taskwidget.py`: a progress line under the existing
    controls.
    - `_ElidedLabel`: small font (0.85 ×), single line. Long text is elided
      on the right (`QFontMetrics.elidedText`, re-elided on resize), with the
      full text as tooltip; the label never widens the window.
    - Hidden while empty, so idle tasks keep the previous compact layout:
      the widget size hint is identical to before.
    - Cleared and hidden in `task_started` and `task_finished`, so also after
      an interrupt or an error.
  - Fluidics task: `FluidicsTaskBase(FluidicsStepsMixin, ProgressModuleTask)`
    reports:
    - `0/N - Moving the needle to tube t` before the first tube.
    - At the start of each step, `i/N - Injecting <product>` or
      `i/N - Incubating <time> s`. Not logged: the existing
      "Step i/N: ..." line is the step's log line.
    - Live in the injection wait, `i/N - Injecting <product> - <injected>/<target> µl`
      (`flow_logic.total_volume`, rounded to 1 µl).
    - Live in the incubation wait, `i/N - Incubating - m:ss left`.
    - `i/N - Moving the needle to tube t` for a needle move during the
      sequence.
    - `N/N - Done` before the summary.
  - `FluidicsStepsMixin` (`fluidics_steps.py`):
    - `_inject(..., label='')`, `_incubate(step, label='')` and
      `_move_needle(tube, label='')` take the progress label.
    - The mixin now uses `_report_progress` / `_report_live`.
    - The needle-move log line "Moving the needle to tube t" is written by
      `_report_progress` and now starts with the step label ("0/5 - Moving
      the needle to tube 1").
  - Test (offscreen, `dummy_config.cfg`; real `TaskRunnerLogic` in its own
    thread, `TaskRunnerGui`, fluidics modules and fluidics GUI; qudi-core
    1.7.0 and 1.8.0): 20/20.
    - The window showed the steps, the live volume and the decreasing
      countdown; live updates never came less than 1.00 s apart.
    - The label was cleared and hidden after a normal end, an interrupt and
      an error (valve failure).
    - The group box grows by one line only while the task runs, and long
      text is elided with the full text as tooltip.
    - The photobleaching SD dummy task runs with no progress, no label and
      the same height.
    - Closing and reopening the Task Runner window during a fluidics run
      gives no error and the next update appears.
    - Fluidics task test 68/68 on both versions.

- `gui/task_runner/taskwidget.py`, `gui/task_runner/main_window.py`
  (2026-10-08): optional start confirmation and end reminder declared by a
  task. Some tasks need a manual hardware step before and after running
  (photobleaching on the SD setup: unplug, then re-plug, the Celesta shutter
  TTL cable). A `ModuleTask` can now define the plain class attributes
  `start_warning` / `end_warning` (task config options are not passed to
  ModuleTasks in qudi-core 1.7.0, hence class attributes, like
  `user_config_path`). The Task Runner GUI, not the task (which runs in a
  worker thread), shows them: `start_warning` in a modal warning dialog
  every time Run is clicked ("Done — start task" / Cancel; Cancel is the
  default and escape button, and Cancel/Esc/closing emits nothing and keeps
  the button enabled); `end_warning` in a non-modal reminder (OK,
  `WA_DeleteOnClose`) when a run this widget saw start ends - success,
  failure or interrupt. The initialising `task_finished()` call made by
  `TaskRunnerGui.on_activate` shows no reminder (gated by a flag set in
  `task_started()`). Confirmation, cancellation and reminder are logged at
  info level. `TaskWidget` gets an optional `task_name` argument (dialog
  titles / log messages), passed by `TaskMainWindow`. Tasks without the
  attributes behave exactly as before; signals, `get_parameters`, the
  interrupt path and `task_runner_gui.py` are unchanged.
- Verified offscreen against `qudi-core==1.7.0` (PySide6) with dummy tasks
  with and without the attributes (dialogs auto-answered, 40/40 checks): no
  dialog and immediate start without attributes; Cancel and Esc emit nothing
  and leave the button enabled; confirm emits `sigStartTask` once with the
  editor values; the dialog is shown on every Run but never on interrupt; no
  reminder on the on_activate-style initialisation (also through
  `TaskMainWindow`); exactly one reminder after a started run for success,
  failure and interrupt. Also checked once with the real modal `exec()`
  (timer-clicked buttons), the compact-layout smoke test, and `py_compile`.
  Still to be checked by JB on the SD microscope.
- `logic/taskrunner_logic.py` (2026-10-12): task `options:` from the config.
  qudi-core's task runner ignored a task entry's `options:` block and
  created every task with no arguments, so machine-specific values (the
  YAML path written by the experiment configurator) had to be hard-coded in
  the task classes. Each task entry may now carry `options:`; they are
  validated in `on_activate` - a mapping with str keys, each key a public
  class attribute the task already declares and not a method, `Connector`,
  Qt signal or property - otherwise activation fails with a clear error
  naming the task, the key and the allowed attributes. The values are set
  with `setattr()` on each new task instance in `__init_task`, so they
  override the class default for that instance only. Run / interrupt
  logic, signals, threading and the Task Runner GUI are unchanged (the GUI
  still reads `start_warning` / `end_warning` from the class). Example:
  `options: user_config_path: '/path/to/photobleaching_task_sd.yaml'`.
  Verified with the real `on_activate` / `__init_task` methods against
  `qudi-core==1.7.0` and 1.8.0: both real configs activate; the option is
  set on the instance and not on the class or on another entry of the same
  class; a task without `options:` is created as before; an unknown key, a
  `_private` key, a method, a Connector, a property, a Qt signal, a
  non-mapping and a non-str key each fail at `on_activate` with a clear
  message.

#### Changed

- `gui/task_runner/taskwidget.py`, `gui/task_runner/main_window.py`
  (2026-10-08): compact Task Runner layout. Each task took far more vertical
  space than its 0-1 parameters needed, so with several tasks per microscope
  the user had to scroll to find the one to run. Causes: no stretch at the end
  of `tasks_layout` (group boxes expanded to share all spare height), a
  run/stop button sized as a square of twice the state-label width with its
  icon scaled to fill it, controls stacked vertically, a parameter grid with
  row stretch / minimum row heights, and a bold +2 pt group-box title that was
  inherited by every label and editor. Now each task is one thin `QGroupBox`
  (bold title at normal size, tight margins) holding a single row
  `[parameters] | [state label] [busy indicator] [run/stop button]`, with the
  controls right-aligned on the first line. Parameters are placed row-major,
  at most 3 label/editor pairs per line, wrapping onto extra lines; a task
  without parameters only shows the controls. The run/stop button is a normal
  `QToolButton` of standard line height with a 16-24 px icon; the
  `CircleLoadingIndicator` has the same size and still retains its space when
  hidden; the state label has a minimum width fitting the longest state text
  so the controls never shift. A trailing stretch packs the tasks at the top
  (new group boxes are inserted before it; the `QScrollArea` is kept). The
  unused `TestToolButton` class was removed (class only, no file deleted).
  **Meaning change**: `TaskWidget(max_columns=...)` is now the maximum number
  of label/editor *pairs per line* (default 3), and `max_rows=...` the maximum
  number of lines (pairs per line = ceil(n_params / max_rows)); previously the
  grid was filled column-major with `max_rows` defaulting to 8. Nothing in the
  repo passes either argument. Unchanged: all signals/slots and connections,
  the start/interrupt logic, `get_parameters`, `task_runner_gui.py` (incl. the
  `DirectConnection` interrupt fix), and the known `_clear_task_widgets` bug
  (iterates over task-name strings and calls `.parent()` on them; still open).
- Verified with an offscreen Qt smoke test (`QT_QPA_PLATFORM=offscreen`,
  PySide6 6.12 + `qudi-core==1.8.0` installed in the dev environment) building
  `TaskMainWindow` with `TestTask`, `TestTask2`, `roi_multicolour_scan_sd` and
  `photobleaching_sd` (`HiM_imaging_SD` could not be imported there: no
  `tkinter`): group-box `sizeHint().height()` went from 258 px for every task
  to 54 px for tasks with 0-1 parameters and 79 px for `TestTask2` (4
  parameters, wrapped onto 2 lines). The run/start/stop/finish slots still
  switch the state label, busy indicator and icon, and the start/interrupt
  signals still emit with the right task name and parameters. The
  `max_columns`/`max_rows` variants and their mutual-exclusion error were also
  checked. Still to be checked by JB on the real setup (qudi-core 1.7.0); the
  saved window geometry may restore the old, large window size the first time.

#### Fixed

- `gui/task_runner/task_runner_gui.py` (2026-10-14): **traceback at qudi
  shutdown** (`AttributeError: 'NoneType' object has no attribute
  'sigStartTask'`, preceded by a PySide "Failed to disconnect" warning).
  `on_deactivate` closed the window before disconnecting `sigClosed`; the close
  emitted `sigClosed` -> `_deactivate_self` -> a second, re-entrant
  `on_deactivate` that set `self._mw = None`, and the outer call then carried
  on with `None`. `on_deactivate` is now idempotent (returns at once without a
  window), disconnects `sigClosed` first, then `sigStartTask` /
  `sigInterruptTask`, then the task-runner signals with `disconnect(slot)`;
  each disconnect goes through `_safe_disconnect`, which ignores
  `RuntimeError` / `TypeError` from an already-gone connection. Then the
  geometry is saved, the window closed and `self._mw` reset. `on_activate`
  (and the direct connection of `sigInterruptTask`) unchanged. Checked
  offscreen with the real task runner: shutdown, closing the window by
  itself, reopening and shutting down again - no traceback, no warning.

- `tasks/dummy_fluidics_task.py` (2026-09-24): removed a non-functional
  `interrupt_task(name)` method that had been added directly to the `TestTask`
  `ModuleTask`. It referenced `self._running_tasks` / `self._thread_lock`,
  which belong to `TaskRunnerLogic`, not to a task - it would have raised
  `AttributeError` if it had ever been called, and in fact nothing called it
  (the GUI's stop button goes through `TaskRunnerLogic.interrupt_task`, not
  through the task itself). This was most likely a confused attempt to port
  the legacy qudi task-abort behaviour, which works very differently:
  qudi-core tasks cannot be stopped from the outside - the task's own `_run()`
  must call `self._check_interrupt()` regularly (as `TestTask._run()` already
  correctly does, via `_interruptible_sleep()`) so that a pending
  `self.interrupt()` request is noticed and unwinds the task, after which
  `_cleanup()` always runs (here: returns the valve to its safe position).
  This part was already correct and is unaffected by this fix.
- `logic/taskrunner_logic.py`: `TaskRunnerLogic.interrupt_task()` used to be
  completely silent; it now logs an info message when an interrupt is
  requested for a running task, and an error message (before raising) when
  asked to interrupt a task that isn't running, so that clicking "abort" in
  the Task Runner GUI is now visible in the log console.
- Verified with a mock test (thread-based, no Qt/qudi-core dependency) that
  interrupting `TestTask` mid-run stops it before its next step, still runs
  `_cleanup()` (valve back to the safe position), and that a normal
  (non-interrupted) run is unaffected by any of the above.
- `gui/task_runner/task_runner_gui.py` (2026-09-25): the above fixes were not
  enough on real hardware - clicking "abort" still had no effect, and the
  "Interrupt requested" log line always carried the same, late timestamp no
  matter when the button was clicked, meaning the click was only reaching
  `TaskRunnerLogic.interrupt_task` once the task had already finished on its
  own. Confirmed against the installed `qudi-core==1.7.0` source
  (`ModuleScript`/`ModuleTask`) that the flag-based interrupt mechanism itself
  is implemented exactly as expected and would take effect immediately once
  actually called - the problem was purely that the call was queued onto
  `TaskRunnerLogic`'s own thread and not being processed in time. Changed the
  `sigInterruptTask` connection from `QueuedConnection` to `DirectConnection`:
  `interrupt_task` only touches state that is already protected by a lock (its
  own `_running_tasks` dict, and the task's own interrupt flag), so there is no
  need to marshal the call through that thread's event queue at all - a direct
  call takes effect immediately regardless of what that queue is doing.
  Confirmed working by JB on real hardware.

### Tasks

#### Added

- ROI scan on the spinning disk: data files in the folder created by ZEN (2026-11-03).
  - `tasks/common/imaging_steps.py`, `SDImagingMixin`: the detection of the
    ZEN data folder moved here from `HiMSDTask`, behaviour unchanged.
    - `_zen_folders()` lists the folders of `self.zen_saving_path` (set by the
      task).
    - `_find_new_zen_folder(folders_before)`: 10 attempts, 1 s apart, same
      errors for no new folder / several new folders; its 1 s wait is the
      mixin's own interruptible wait (`_zen_wait`).
    - `_create_zen_metadata_folder(zen_directory)` creates
      `<ZEN folder>/metadata`.
    - `HiMSDTask` uses them; its own copies were removed. Hi-M behaviour and
      file names are unchanged (prefix '').
  - `tasks/roi_multicolour_scan.py`:
    - `RoiScanTaskBase`: hooks `_read_data_location(params)` (default:
      `save_path`, required) and `_create_data_folder()` (default:
      `_create_directory(save_path)`, which sets `self.prefix`) replace the
      direct use of `save_path`. Dummy and RAMM unchanged.
    - `RoiScanSDTask` reads `zen_saving_path` instead of `save_path`, checked
      before any hardware call: missing or not an existing folder gives an
      error.
    - `_prepare_imaging` lists the folders of `zen_saving_path`, runs the SD
      preparation ('Waiting for ZEN "ready"' progress, laser source, wait for
      ZEN ready), then finds the new ZEN folder.
    - `_create_data_folder` creates `<ZEN folder>/metadata` for
      `parameters.yml` and `movie_name.txt`. `self.prefix` = folders in
      `zen_saving_path` before ZEN started + 1, on 3 digits.
    - Movie names: `scan_<prefix>_<roi number>_ROI`, with `_DAPI` / `_RNA`
      (these flags now only affect the movie names, ZEN names the folder).
      The ZEN settings box stays first.
  - Experiment definition
    `custom_experiments_config/spinning_disk/roi_multicolour_scan.yaml`:
    `zen_saving_path` (required) added; `save_path` hidden and not required
    (kept in the file).
    - The experiment configurator shows the ZEN saving folder field
      (`Zen_saving_folder_lineEdit`) for this experiment; checked offscreen.
    - `dummy/roi_multicolour_scan_sd.yaml` does not exist (the dummy setup
      has no SD ROI scan task), so it is not added.
  - Tests (qudi-core 1.8, `tests/test_roi_scan_zen_folder.py`, 10/10, 34 s,
    `zen_saving_path` with 2 existing folders, ZEN folder created by the fake
    TriggerLogic at "ready"):
    - ROI scan SD with 2 ROIs: files in `<new folder>/metadata`, prefix 003,
      `scan_003_000_ROI`; with dapi, `scan_003_DAPI_000_ROI`.
    - No new folder / two new folders: clear error, cleanup as usual.
    - `zen_saving_path` missing or not a folder: error before any hardware
      call.
    - Hi-M SD with 1 probe and 2 ROIs: files in `<new folder>/metadata`,
      names `scan__RT1_000_ROI`.
    - ROI scan dummy: own folder under `save_path`, names unchanged.
  - SD runs of `test_param_hints.py`, `test_roi_scan_progress.py` and
    `test_roi_scan_zen_checklist.py` updated: `zen_saving_path` plus a fake
    ZEN folder (`_short.ZenFolders`). All three pass.

- ROI scan on the spinning disk: ZEN settings box before the scan (2026-11-03).
  - New `gui/task_runner/dialogs.py`:
    - `build_confirmation_box(parent, title, text, ok_text)` returns
      `(box, ok_button)`: warning icon, buttons `ok_text` / Cancel, Cancel the
      default and Escape button, application modal; `is_confirmed(box,
      ok_button)` reads the answer.
    - `build_reminder_box(parent, title, text)`: non-modal box with an OK
      button.
    - `taskwidget.py` builds its start_warning ("Before starting: <task>",
      "Done — start task" / Cancel) and end_warning boxes with them: same
      title, text, buttons and behaviour as before.
  - New `tasks/common/popups.py`:
    - `show_warning_popup` (non-modal warning) moved here from
      `common/fluidics_steps.py`, which imports it; no change for the
      fluidics and Hi-M tasks.
    - New `ask_confirmation(task, title, text, ok_text='Done - continue')`
      builds the box with `build_confirmation_box` in the GUI thread (called
      from the task thread) and shows it modal.
    - The task thread waits for the answer and calls `task._check_interrupt()`
      at least every 0.1 s; an interrupt closes the box and raises as usual.
    - Returns True for `ok_text`, False for Cancel or a closed window. Without
      a GUI it logs the text as a warning and returns True.
  - `tasks/roi_multicolour_scan.py`:
    - New hook `RoiScanTaskBase._confirm_before_start()` (default True),
      called once the ROIs of the run are known, before any hardware call or
      GUI lock.
    - If it returns False, the task logs "ROI scan cancelled by the user",
      returns `{'cancelled': True, 'imaged_rois': []}` and the cleanup
      restores nothing.
    - `RoiScanSDTask._confirm_before_start` shows the box "ZEN settings": "In
      block 7, check the following info: 1- the following channels should be
      selected: <wavelengths of the imaging sequence, in order> 2- the number
      of loops for blocks 4>9 should be <ROIs of this run>".
    - It also logs the channels and the line "ZEN: set the number of
      acquisition loops to <n>", which moved there from
      `RoiScanSDTask._prepare_imaging`. That method keeps the progress
      'Waiting for ZEN "ready"'.
    - Dummy and RAMM: no box (base default).
  - Tests (qudi-core 1.8, `tests/test_roi_scan_zen_checklist.py`, 12/12, 11 s):
    - 'Done - continue': 2 ROIs scanned, no hardware call before the answer.
    - Cancel: finished, only `load_roi_list` called, GUIs not locked.
    - Interrupt while the box is open: task stops, box closed.
    - `start_roi` 'ROI_005' of 20 ROIs: 16 loops; channels in the order of
      the imaging sequence.
    - Fluidics dummy without needle position: the warning box still appears.
    - Photobleaching start warning: same title, text, icon, buttons, default
      / Escape button and modality as before; Cancel prevents the start.
  - Regression suites adapted (not run for this change):
    - the SD runs of `test_param_hints.py` and `test_roi_scan_progress.py`
      answer the box through `_short.AutoAnswer`;
    - `test_fluidics_task.py` reads the warning box list from
      `tasks/common/popups.py`.
- Data folders defined once, in the logic that owns the data (2026-11-03).
  - `logic/roi_logic.py`: option `roi_list_directory` (default '', warned if
    missing), read-only property `roi_list_directory`.
  - `logic/injections_configurator_logic.py`: option `injections_directory`,
    read-only property `injections_directory`.
  - `logic/experiment_configurator_logic.py`: optional connectors
    `roi_logic` and `injections_logic` (read-only use); properties
    `roi_list_directory` and `injections_directory`, '' if not connected.
  - GUIs:
    - ROI GUI: the save path field (also the start folder of the load
      dialog) starts at `roi_logic.roi_list_directory`.
    - Injections GUI: the load / save dialogs start at the logic folder.
    - Experiment configurator: the ROI list / injections dialogs start at the
      folders of the connected logic modules.
  - The former GUI options (`roi_gui` and injections GUI `default_path`,
    configurator `default_roi_path` / `default_injections_path`) are still
    read.
    - Each one still set gives one warning at activation, naming the config
      line to move or remove.
    - The logic folder is used when it is set, otherwise the GUI value; the
      configurator then falls back to its `default_path`.
  - Configs (SD, RAMM, OPM, dummy):
    - the folder values moved from the GUI options to `roi_logic:
      roi_list_directory` and `injections_configurator_logic:
      injections_directory` (where present);
    - `experiments_configurator_logic` connected to `roi_logic` /
      `injections_configurator_logic` where they exist;
    - the duplicated GUI options removed. On the SD the configurator dialogs
      now open in the ROI list and injections folders.
  - Tests (`tests/test_data_folders.py`, 7/7, 4 s, dummy config):
    - all dialogs start in the logic folders;
    - an old config gives one warning per option and uses the logic values
      (the GUI values when the logic options are not set);
    - a configurator without roi_logic / injections logic falls back to
      `default_path`.

- `tasks/him.py` (2026-10-19): **Hi-M task**. Checks first, then for each
  probe (RT), sorted by tube: hybridization -> imaging of every ROI ->
  photobleaching -> needle rinse. Translated from
  `legacy/HiM_imaging_SD.py` and `legacy/HiM_imaging_RAMM.py`. The fluidics
  steps (`FluidicsStepsMixin`), the ROI imaging (imaging mixins) and the
  progress display (`ProgressModuleTask`) are reused unchanged.
  - `HiMTaskBase(FluidicsStepsMixin, ProgressModuleTask)`:
    - Connectors: valve, flow, robot, ROI and laser logic, plus
      `trigger_logic` (optional).
    - Options: `user_config_path`, `probe_valve_number`; class attribute
      `needle_rinsing_duration_s = 30`.
    - Hooks: `_read_microscope_parameters`, `_check_microscope`,
      `_create_data_folder` (default `save_path/YYYY_MM_DD/NNN_HiM_<sample>`)
      and `_file_name` (`scan_{prefix}_{RT}_{roi number}_ROI`).
  - Run:
    1. Experiment YAML and injections file (hybridization and
       photobleaching lists, `probe_needle_mode`, missing -> 'next').
    2. All checks before any hardware call, every problem in one error:
       - both lists checked with `_validate` (problems prefixed with the
         list name);
       - probes not empty;
       - needle position defined (warning and message box as in the
         fluidics task);
       - ROI list loaded and not empty;
       - with 'next', the extra tubes of a cycle must not be another probe
         and the last tube must exist on the robot;
       - setup checks (`_check_microscope`).
    3. GUIs locked (valves, flow control, robot, ROI tracking / actions,
       lasers; lasers stopped); scan stage velocity.
    4. Plan logged.
    5. `_prepare_imaging()`, data folder, `HiM_parameters.yml`.
    6. Cycles, with progress "Cycle i/N - RT", "... - Hybridization k/K - ...",
       "... - ROI j/M", "... - Photobleaching k/K - ...", "... - Rinsing
       needle - s left":
       - hybridization: needle to the probe tube, `start_valve_positions`,
         the steps, `cleanup_valve_positions`;
       - imaging: each ROI, then back to the first ROI;
       - photobleaching: buffer valve only, the needle is not moved;
       - needle rinse: `flow_logic.start_rinsing()`, then wait for the end
         of the rinse (timeout duration + 30 s).
    7. "N/N - Done" and a summary.
  - `_cleanup()`: pressure regulation, volume measurement and rinsing
    stopped, pressure 0, `cleanup_valve_positions`, `_end_imaging()`, stage
    back to the first ROI at its previous velocity, GUIs unlocked. Each step
    is protected on its own.
  - The rinse is started (and stopped in cleanup) in the flow logic's
    thread, through a small `_Invoker` object: `start_rinsing()` starts a
    QTimer of the flow logic. Called from a task QThread, Qt refuses to
    start that timer ("Timers cannot be started from another thread") and
    the rinse never ends; checked offscreen.
  - Setups:
    - `HiMSDTask(SDImagingMixin, HiMTaskBase)`, valve layout of
      `FluidicsSDTask`:
      - reads `zen_saving_path`, `zen_ref_images_path` and
        `correlation_threshold`; both paths must be existing folders;
      - logs "ZEN: number of acquisition loops = N x M = ..., C = <laser
        lines>, Z = <planes>";
      - SD imaging preparation, then the new ZEN folder (folders after minus
        before; 10 attempts 1 s apart; none or several raise with the legacy
        messages);
      - qudi files go in `<ZEN folder>/metadata`; prefix '' as in the legacy
        SD task, e.g. `scan__RT1_007_ROI`;
      - `_check_autofocus` is a PLACEHOLDER: one warning per run, and the
        to-do from the legacy is in its docstring.
    - `HiMRAMMTask(RAMMImagingMixin, HiMTaskBase)`: PLACEHOLDER, valve layout
      of `FluidicsRAMMTask`. `_check_microscope` reports "Hi-M imaging on the
      RAMM is not migrated yet (focus logic, FPGA) - see
      legacy/HiM_imaging_RAMM.py", so the task stops before any hardware
      call. The legacy to-do is in the class docstring.
    - `HiMDummyTask(DummyImagingMixin, HiMTaskBase)`: RAMM valve layout on
      the dummy valves, data folder from the experiment YAML `save_path`.
  - `tasks/common/imaging_steps.py`: `SDImagingMixin._image_roi` calls
    `self._check_autofocus(roi_name)` after the ZEN autofocus block and before
    the 2 s wait / acquisition block (legacy order). `_check_autofocus` does
    nothing in the mixin.
  - Configs:
    - `spinning_disk/him_epi.yaml` and `dummy/him_epi_sd.yaml`:
      `save_network_path`, `transfer_data` and `email` get `visible: false`
      (kept, `required: false`).
    - New `dummy/him_dummy.yaml` (Hi-M Dummy, `save_path`, output
      `him_task_dummy.yaml`), registered in `dummy_config.cfg`.
    - New `dummy/him_test_injections.yml`: buffers SSC / Wash buffer /
      Imaging buffer / Probe (7), probes RT1 (tube 1) and RT2 (tube 2), 20 µl
      steps, one 10 s incubation, two photobleaching steps.
    - `dummy_config.cfg`: `him_dummy` task entry (`HiMDummyTask`,
      `probe_valve_number` 7).
    - `Spinning_disk_config.cfg` (`HiMSDTask`, `probe_valve_number` 3) and
      `RAMM_config.cfg` (`HiMRAMMTask`): commented-out `him` entries.
  - Tests (offscreen; qudi-core 1.7.0 and 1.8.0):
    - ROI scan SD (stand-in logic, fake TriggerLogic), before / after the
      hook: identical calls with arguments, order, timing to 0.5 s and log
      lines, for a full run (45 calls) and an interrupt (37 calls).
    - Hi-M test 35/35 (dummy_config modules: dummy valve, pumps, flow sensor,
      flow logic, robot, ROI and laser logic):
      - full 2-probe run: step order checked call by call, needle tubes
        1 / 2, `movie_name.txt` names (`scan_001_RT1_000_ROI` ...),
        `HiM_parameters.yml`, progress labels, end state;
      - interrupt during the hybridization, the imaging and the rinse:
        cleanup state each time (pressure 0, loops stopped, valves c=1 b=1
        a=1, stage back to the first ROI at its previous velocity, GUIs
        unlocked);
      - errors before any hardware call: unknown product (each list),
        missing needle position, 'next' tube colliding with a probe, empty
        ROI list, and all of them at once (4 problems in one error);
        'same' mode with two probe injections runs;
      - `HiMSDTask` with a fake TriggerLogic creating the ZEN folder when
        "ready" is raised: folder found (an older folder and a file
        ignored), metadata subfolder, ZEN log line, placeholder logged once;
        no new folder or two new folders -> clear error and cleanup; missing
        `zen_saving_path` -> error before any hardware call;
      - `HiMRAMMTask`: stops with the placeholder message, nothing moved.

- **Superseded same-day**: an earlier version of this entry (and of
  `tasks/roi_multicolour_scan_sd_task.py` itself) ported the legacy ROI task's
  autofocus handshake and per-plane laser/camera loop as well. JB clarified
  that on the spinning-disk setup ZEN itself now drives z-stack acquisition,
  autofocus, *and* image acquisition, and that the Lumencor is switched by a
  dedicated TTL box that ZEN controls directly - none of that is qudi's job
  any more. The task below replaces that version; it never shipped to JB or
  was committed, so there is nothing to migrate away from.
- `interface/trigger_sync_interface.py` + `hardware/interfuse_hardware/daq_trigger_sync.py`
  (2026-09-26): new `TriggerSyncInterface` (`send_trigger()` /
  `is_triggered()`) and its DAQ-backed implementation `DaqTriggerSync`, for a
  single start/done trigger handshake with external acquisition software
  (ZEN) over one named DAQ digital-output / digital-input channel pair. Mirrors
  the existing `daq_pump_controller.py` pattern (one interfuse instance per
  physical channel pair, connecting to `daq`) rather than having a task talk
  to the `daq` connector directly - JB's call, matching how the pumps are
  already wired. A setup that needs several independent handshakes (e.g. a
  separate autofocus-start pair later on) connects a separate instance per
  pair, same as `rinsing_pump`/`fluidics_pump` today.
- `tasks/roi_multicolour_scan_sd_task.py` (2026-09-26): new qudi-core
  `ModuleTask` translation of the legacy `tasks/ROI_multicolour_imaging_SD.py`,
  scoped down to exactly two responsibilities per ROI: move the stage there,
  then run one start/done trigger handshake with ZEN through the `sync`
  connector (a `DaqTriggerSync` instance) and wait for it to confirm done. No
  autofocus, laser control, or per-plane loop on qudi's side - see above. The
  legacy file is untouched. Two deliberate differences from a straight port of
  the parts that remain, discussed with JB beforehand:
  - Interruption is exception-based (`self._check_interrupt()`, raising
    `ModuleScriptInterrupted`), matching qudi-core's single-`_run()`-call
    model, instead of manually threading `if not self.aborted` through every
    subsequent block as the legacy `runTaskStep()` did (which is fragile - see
    e.g. the legacy ROI task's own `runTaskStep()` return statement, which
    forgets to `and not self.aborted`, unlike the HiM task's equivalent line).
    `_cleanup()` is called unconditionally by the `ModuleTask` base whenever
    `_run()` finishes, raises, or is interrupted, and always returns the stage
    to the first ROI, resets the stage velocity, and re-enables the ROI GUI
    actions.
  - Resumability: an interrupted run can be relaunched with `resume=True` and
    will skip every ROI already confirmed done by ZEN, continuing in the same
    output directory, instead of requiring the whole ROI list to be redone.
    Progress is checkpointed to a small YAML file next to the run's own
    `save_path` (`.<sample_name>_roi_scan_checkpoint.yaml`, at a location
    stable across runs so it can be found before any new directory is
    created) after every ROI completes; a checkpoint marked `completed: true`
    (or one that does not match the current sample name / ROI list) is not
    resumed from, and `resume=True` with nothing valid to resume from falls
    back to starting fresh (logged as a warning). An ROI only counts as done
    once ZEN's own "done" trigger has been seen for it, so an ROI interrupted
    mid-handshake is simply redone in full on the next launch, never resumed
    partway.
  - The metadata sidecar file (`parameters.yml`) is now purely descriptive
    (sample name + each ROI's stage position) - it no longer records
    `num_z_planes`/`imaging_sequence`, since ZEN now owns those parameters and
    qudi never acts on them. Flagged as an assumption for JB to confirm or
    override.
  - **Resolved (2026-09-28)**: the open question above - JB confirmed the
    one-time "ZEN ready" wait should be kept ("it allows us to make sure the
    task is starting properly before moving to the first ROI") and, when
    asked whether it should reuse the per-ROI start/done pair or a separate
    channel, pointed to the legacy task: "two channels (7 and 8) were used to
    monitor ZEN activity. Please keep the same structure." Implemented as a
    genuinely separate, one-way channel pair, matching the legacy `OUT7_ZEN`
    (ready, qudi only polls it, never triggers it) / `OUT8_ZEN` (per-ROI
    done) structure:
    - `DaqTriggerSync.trigger_channel` is now an optional `ConfigOption`
      (`default=None`, was `missing='error'`); an instance configured with
      only a `done_channel` is watch-only and its `send_trigger()` raises a
      clear `RuntimeError` if ever called, rather than silently doing
      nothing.
    - `RoiScanTask` gained a second connector, `ready` (same
      `TriggerSyncInterface`, a separate `DaqTriggerSync` instance backed by
      the ready-only channel), and a new `_wait_for_ready()` step that runs
      once, before the ROI loop, right after the stage/GUI setup and before
      the run directory is created. Same no-timeout, interruptible-poll shape
      as `_wait_for_done()`, since there is no way to bound how long the user
      takes to select the right ZEN experiment block and click "Start
      Experiment".
    - Using a separate channel (rather than reusing the per-ROI start/done
      pair as a generic ping) was a deliberate physical-safety choice: qudi
      never writes to the ready channel, so this cannot cause ZEN to perform
      a spurious acquisition while the task is only checking connectivity.
  - Verified end-to-end with the mock test suite (46 checks, up from 37):
    normal completion, mid-scan interrupt, resume skipping already-done ROIs
    and reusing the same output directory, resume with no matching
    checkpoint, the ZEN-timeout error path (reported as `RuntimeError`,
    deliberately not treated as an interrupt), `DaqTriggerSync` itself
    against a fake DAQ (including the new watch-only/no-`trigger_channel`
    behaviour), a full integration run of the real task driven by two real
    `DaqTriggerSync` instances (per-ROI `sync` + watch-only `ready`), the
    task waiting through several `ready` polls before touching the ROI list,
    and an interrupt fired while still waiting for `ready` (before any ROI is
    touched) still running cleanup correctly.
  - Also noted in passing while reading `laser_control_logic.py` (independent
    of this task, which no longer touches the laser at all, but still a real,
    contained defect worth fixing separately): `stop_laser_output()` checks
    `if self.enabled:`, but `on_activate()` only ever sets a plain
    `self.enabled = False` that nothing updates afterwards - the real state
    lives in `self._enabled` (via `set_laser_enabled` / `set_laser_disabled`).
    So `stop_laser_output()` currently never does anything, and would raise
    (calling a `self.voltage_off()` that doesn't exist on the class) if
    `self.enabled` were ever `True`.
- `laser_control_logic.LaserControlLogic.ensure_ready()` (2026-10-01): JB's
  own extension of `roi_multicolour_scan_sd_task.py` (connecting it to
  `TriggerLogic` and a laser, see the DAQ section above) needed to confirm
  the laser source itself is ready before an acquisition, without actually
  enabling any line - but the only way to reach the hardware's
  `ensure_ready()` was `set_laser_enabled()` immediately followed by
  `set_laser_disabled()`, which JB found "quite convoluted" and asked about.
  Worth noting why it was more than just convoluted: `set_laser_enabled()`
  also calls `enable_all_lines()`, and since the task already loads the
  imaging sequence's intensities before this point
  (`_load_user_parameters()`), that briefly wrote real non-zero voltage to
  the DAQ-controlled source for every allowed line - a genuine, if brief,
  physical emission pulse that had nothing to do with checking readiness,
  immediately undone by the following `set_laser_disabled()`. Added
  `ensure_ready()` to `LaserControlLogic` as a direct passthrough to
  `self._laser.ensure_ready()`, touching nothing else (`_enabled`,
  `enable_all_lines()`, `disable_all_lines()` are untouched) - confirmed
  safe by checking both `LaserControlInterface` implementations:
  `DaqLaserController.ensure_ready()` is a no-op, while
  `LumencorCelesta.ensure_ready()` wakes the source from standby and waits
  for it to report ready, with no line-state side effects either way.
  `roi_multicolour_scan_sd_task.py` now calls `self._laser_logic.ensure_ready()`
  directly instead of the enable/disable pair. Verified with a new mock test
  (`t16_laser_ensure_ready.py`, loading the real `laser_control_logic.py`):
  `ensure_ready()` reaches the hardware and never touches
  `enable_all_lines()`/`disable_all_lines()`/`_enabled`, and
  `set_laser_enabled()`/`set_laser_disabled()` are unaffected.
- `roi_multicolour_scan_sd.py._checkpoint_path()` (2026-10-02): the resume
  checkpoint was being written as a hidden dotfile
  (`.<sample_name>_roi_scan_checkpoint.yaml` in `self.save_path`) - JB
  flagged that saving it like a cache file isn't ideal and asked for it as
  a regular file if nothing argues against that. Nothing does: `_load_checkpoint()`/
  `_save_checkpoint()` only ever go through `os.path.exists()`/`open()`/
  `yaml.safe_load()`/`yaml.safe_dump()`, none of which treat a leading dot
  specially - the only effect of the dot was hiding the file from `ls`,
  file managers, and any `glob()`-based tooling that doesn't special-case
  dotfiles. Dropped the leading dot, so the file is now
  `<sample_name>_roi_scan_checkpoint.yaml`, sitting as a plain, visible
  file directly in `self.save_path` (alongside the dated per-run output
  folders). One minor side effect worth knowing about: it'll now show up
  in that directory listing like any other file - previously it didn't.
  Also worth knowing, unrelated to today's change but adjacent: this file
  is never deleted, even once `completed=True` is reached, so one
  `<sample_name>_roi_scan_checkpoint.yaml` will persist indefinitely per
  sample name in `self.save_path` - happy to clean that up too if wanted,
  but leaving it as-is for now since it wasn't what was asked. Verified by
  direct diff (one line changed, only the leading dot removed) plus
  `py_compile` - a literal filename change like this has no behavior to
  exercise beyond that.
- `tasks/photobleaching_sd.py` (2026-10-08): `PhotoBleachingTask` declares
  `start_warning` (disconnect the TTL cable from the Lumencor/Celesta shutter
  input before starting, otherwise the lasers will not emit) and
  `end_warning` (reconnect it before any imaging task), shown by the Task
  Runner GUI (see Task runner > Added). No other change to the task.
- `tasks/photobleaching.py` (2026-10-09):
  new `PhotoBleachingRAMMTask` (no warnings; `user_config_path = 'TO FILL'`
  until the RAMM YAML location is known - the task then refuses to run with
  "user_config_path not set for PhotoBleachingRAMMTask — fill it in
  photobleaching.py", before any hardware call; commented config example in
  its docstring, not added to `RAMM_config.cfg`, which has no
  `laser_control_logic` yet). New dummy subclasses, at the end of
  `photobleaching.py` (one file for all setups),
  `PhotoBleachingSDDummyTask` / `PhotoBleachingRAMMDummyTask`: the real
  SD/RAMM code on the dummy hardware, only `user_config_path` differs
  (`/home/jb/qudi/qudi_task_config_files/photobleaching_task_sd.yaml` /
  `..._RAMM.yaml`). They first lived in a separate dummy file, folded into
  `photobleaching.py` the same day. Registered in `dummy_config.cfg` as
  `photobleaching_sd_dummy` / `photobleaching_ramm_dummy` (connecting
  `roi_logic` and `laser_control_logic`). New experiment definition
  `custom_experiments_config/dummy/photobleaching_sd.yaml` (copy of the SD
  one, named `photobleaching_SD` so it does not clash with the dummy
  `photobleaching_RAMM`), added to the dummy configurator's `experiments`.
- `tasks/psf_stack_opm.py` + `OPM_config.cfg` (2026-10-13): new
  `PsfStackTask`, a first, software-timed PSF z-stack acquisition on the OPM
  over galvo positions and laser lines. For each galvo voltage
  (`galvo_start_v` → `galvo_stop_v`, step `galvo_step_v`; the task stops if
  `galvo_logic.set_voltage` returns `False`), a z-stack around the focus the
  user set by hand (`z_focus` read once from `roi_logic.stage_position`,
  ±`z_half_range_um`, step `z_step_um`; x and y never change), one image per
  laser line at each plane (`laser_lines`, fired in order: reset, set
  intensity, lasers on, snap, lasers off). Experiment parameters are class
  attributes ("EXPERIMENT PARAMETERS - edit here"); `data_root` and
  `metadata_template` come from the task `options:` in the config (clear
  error at run start if missing). Before any hardware call it checks the
  steps, the galvo limits, the laser lines (exist + allowed), the camera,
  the stage z axis and the live mode, then logs the totals and the disk
  estimate. Output: `<data_root>/<YYYY-MM-DD>/psf_<HHMMSS>/` (never
  overwritten), one `galvo_NNN/` per position with one uint16 TIFF per laser
  line (`{wavelength}nm.tif`, frames appended as they arrive with
  `tifffile.TiffWriter`, z order) and a `metadata.txt` from the OPM template
  (Acquisition fields + a new `PSF` section), plus `galvo_positions.csv`
  (one row per completed position). The per-plane step is one method,
  `_acquire_plane`, to be replaced by a DAQ-triggered version later. A
  failed snap is detected even though `camera_logic` keeps the previous
  image. Interrupt is checked before every image; cleanup (never raises)
  switches the lasers off, sends the galvo to rest, the stage back to focus,
  closes the TIFFs (partial files kept, only complete planes written) and
  restores the previous camera and exposure. Known limits: software-timed,
  lasers on during the camera overhead, one camera. Registered as
  `psf_stack` in `OPM_config.cfg` (same `D:\DATA` and template path as
  `basic_imaging`). Verified against `qudi-core==1.7.0` and 1.8.0 with fake
  camera / laser / galvo / ROI logic connected through qudi's connectors
  (52/52 checks): call order per plane, x/y fixed, 3 folders × 2 TIFFs ×
  5 frames in z order, metadata and CSV content, end state; 1.0 → 2.0 V at
  0.1 V gives exactly 11 voltages; galvo outside its limits, a blocked or
  unknown laser line, missing `data_root` / `metadata_template`, a stage
  without z axis, bad steps and an unknown camera all fail with no hardware
  action and no folder; a galvo failure mid-run stops the task with only the
  completed positions in the CSV; an interrupt stops before the next image
  with a safe end state and readable partial TIFFs; a stale camera image is
  detected. Still to be checked by JB on the OPM.
- `logic/roi_logic.py` (2026-10-13): `roi_logic._move_stage` made public as
  `move_stage` (no behaviour change: `(x, y, z)` in ROI order, x/y always
  sent, z only if the stage has a z axis, returns `True` if accepted, emits
  `sigStageMoved`), for tasks that need absolute moves - e.g. the PSF task's
  z-only moves. Its only callers, `go_to_roi` / `go_to_roi_xy`, were updated
  and send exactly the same stage commands as before (checked against the
  previous file, with and without a z axis).

#### Changed

- `tasks/roi_multicolour_scan.py` (2026-10-23): the ROI scan reports its
  progress in the Task Runner window, using the mechanism of the fluidics,
  photobleaching and Hi-M tasks (`tasks/common/progress.py`). Hardware calls,
  their order and timing, and the data files are unchanged;
  `tasks/common/imaging_steps.py` is not touched.
  - `RoiScanTaskBase` derives from `ProgressModuleTask` instead of
    `ModuleTask`; the subclasses are unchanged. `progress_interval_s` (1.0)
    becomes a task-runner option, as for the other progress tasks.
  - Progress, with M the number of ROIs scanned in this run (from
    `start_roi`) and j the index in this run:
    - `0/M - Preparing imaging` before `_prepare_imaging()` (logged).
    - `RoiScanSDTask._prepare_imaging` then shows `0/M - Waiting for ZEN
      "ready"` before calling the SD mixin. Not logged: the mixin's "Waiting
      for ZEN to signal it is ready..." line stays the log.
    - `j/M - ROI j/M - <roi>` before each move. Not logged: the "Moving to
      <roi>" line stays the log.
    - `M/M - Done` after the last ROI. Not logged: "All ROIs done." stays the
      log.
  - Class docstring: progress paragraph.
  - Tests (offscreen; qudi-core 1.7.0 and 1.8.0):
    - Task Runner window (real `TaskRunnerLogic` and `TaskRunnerGui`, Run
      button, real `roi_logic` / `laser_control_logic` of `dummy_config.cfg`,
      `RoiScanDummyTask` from its entry), 11/11:
      - with `start_roi` empty, the label shows `ROI 1/3 - ROI_000` ...
        `ROI 3/3 - ROI_002`, then `Done`;
      - with `start_roi` `ROI_001`, it shows `ROI 1/2 - ROI_001` and `ROI 2/2 -
        ROI_002`;
      - the label is cleared and hidden after the end, after an interrupt
        during ROI 2 and after an error at the move to ROI 2;
      - `RoiScanSDTask` with a fake TriggerLogic shows `Preparing imaging`,
        `Waiting for ZEN "ready"`, the three ROIs, then `Done`.
    - `RoiScanSDTask` before / after (stand-in logic, fake TriggerLogic):
      identical trigger / stage / laser calls with arguments and order,
      timing to 0.5 s and result, for a full run (45 calls) and an interrupt
      (37 calls). The only log difference is the new line "0/3 - Preparing
      imaging".

- `tasks/him.py` (2026-10-23): needle position not defined -> the Hi-M task
  ends as finished, as the fluidics task does. Before, it showed the warning
  pop-up but also added a problem to the check list and raised
  `RuntimeError`, so the Task Runner reported a failed task.
  - `HiMTaskBase._run`: the robot origin is checked right after reading the
    experiment file and the injections file, before the other checks. If it
    is not defined: `_warn_needle_position()` (warning + non-modal message
    box) and return `{'aborted': 'needle position not initialised',
    'cycles_done': 0}`. There is no logic call before this point (no ROI
    list load, no valve / robot / stage / pressure call, no GUI lock), so
    `_cleanup()` restores and unlocks nothing.
  - The "needle position (robot origin) is not defined" entry is removed
    from the problem list; class docstring updated.
  - Test (offscreen, `dummy_config.cfg` modules; qudi-core 1.7.0 and 1.8.0):
    - With the origin not set, alone or together with an unknown product,
      the task ends as finished with the result above.
    - The warning is logged with no error log, and one non-modal pop-up is
      created in the GUI thread.
    - No logic call is recorded and no GUI lock is set.
    - With the origin set, the full 2-probe run, the interrupts, the other
      errors (now 3 problems "at once"), the SD task with a fake ZEN and
      the RAMM placeholder are unchanged.

- `tasks/photobleaching.py` (2026-10-16): the photobleaching task reports its
  progress in the Task Runner window, using the mechanism of the fluidics
  task (`tasks/common/progress.py`). Hardware calls, their order and timing
  are unchanged.
  - `PhotoBleachingBase` derives from `ProgressModuleTask` instead of
    `ModuleTask`; the subclasses (`PhotoBleachingSDTask`,
    `PhotoBleachingRAMMTask`) are unchanged, including the start / end
    warnings. `progress_interval_s` (1.0) is a new task-runner option,
    inherited from `ProgressModuleTask`.
  - Progress, with N ROIs and i the ROI index (1-based):
    - `i/N - ROI i/N - moving to <roi>` before the move. Not logged: the
      existing "Moving to <roi>" line stays the log of this step.
    - `i/N - ROI i/N - illuminating <T> s` once the lasers are on (logged).
    - `i/N - ROI i/N - <s> s left` during the illumination: seconds rounded
      up, at most one update per second.
    - `N/N - Done` after the last ROI (logged).
  - `_move_to_roi(roi_name, label='')` and `_illuminate_roi(label='')` take
    the ROI index label. `_interruptible_wait(duration_s, on_wait=None)` still
    checks for an interrupt every 0.1 s and, if given, calls `on_wait(seconds
    left)` before each sleep; without it, it only waits as before.
  - Test (offscreen, `dummy_config.cfg` entry `photobleaching_sd_dummy`;
    qudi-core 1.7.0 and 1.8.0): 19/19.
    - Same hardware calls, arguments, order and illumination times as the
      previous file, for a normal run (30 calls) and an interrupt during
      ROI 2 (24 calls).
    - In the Task Runner window (real `TaskRunnerLogic` and `TaskRunnerGui`,
      Run button), the line showed the move and the illumination of each
      ROI, then "ROI i/3 - 4/3/2/1 s left" one second apart.
    - The line was cleared after the end, an interrupt and an error.
    - The start confirmation (modal) and the end reminder (non-modal) of
      the SD task appeared as before.
- `tasks/psf_stack_opm.py`, `tasks/roi_multicolour_scan_sd.py` (2026-10-14):
  scan stage speed, camera from the experiment configurator, snap check.
  - Stage speed: `scan_stage_velocity` is a class attribute (PSF:
    `{'z': 500.0}` µm/s, slow z moves avoid stage ringing between planes; SD:
    `{'x': 1000.0, 'y': 1000.0}`). At run start the current velocity of these
    axes is read (`roi_logic.get_stage_velocity`) and the scan velocity set
    (a refusal stops the task); the cleanup restores the velocity read at
    start (error logged on failure). `idle_stage_velocity` removed (and from
    the SD config example).
  - PSF cleanup sends the galvo to the optical axis
    (`galvo_logic.go_to_optical_axis()`), no longer to rest.
  - PSF camera: the `camera_name` option is gone; the camera comes from the
    experiment YAML (key `camera`, in `_CONFIG_KEYS`), still checked against
    `get_available_cameras()`, selected at start, previous camera + exposure
    restored by the cleanup.
  - PSF setup options: `_UNSET` removed; `user_config_path` and
    `metadata_template` must be set (None / empty -> error naming the option)
    and point to existing files.
  - PSF snap: `_acquire_plane` uses the frame returned by
    `camera_logic.start_single_acquisition()` (no `get_last_image()`, no
    "previous image" comparison); a missing frame stops the task.
  - PSF metadata: Acquisition `selected_camera` (template key) and PSF
    `z_scan_velocity_(µm/s)`. Unused `from time import sleep` removed.

- `tasks/roi_multicolour_scan.py` (2026-10-16): **start ROI instead of
  checkpoint / resume**. The imaging mixins (`SDImagingMixin`, ...) and the
  rest of the task are unchanged.
  - `_run(self, start_roi: str = '')` replaces `_run(self, resume_from_roi:
    bool = False)`; the Task Runner shows a `start_roi` text field.
    - `''` starts at the first ROI. Otherwise `start_roi` is a ROI name of
      the loaded list (e.g. `ROI_005`) or a 1-based position (e.g. `5`);
      spaces are stripped.
    - It is checked by `_start_index()` right after the ROI list is loaded,
      before any hardware call. An invalid value raises `ValueError` with
      the valid range and the first / last ROI names, e.g. "start_roi '99'
      is not valid: expected a ROI name of the list or a position from 1 to
      5 (first ROI ROI_000, last ROI ROI_004)".
    - The scan runs from that ROI to the end of the list, in list order.
  - Removed: `_checkpoint_path`, `_load_checkpoint`, `_save_checkpoint`,
    `_imaged_rois`, the `<sample_name>_roi_scan_checkpoint.yaml` file, every
    resume log message and the resume docstring paragraphs.
    - Each run creates a new data folder (`_create_directory`).
    - The summary keeps `imaged_rois`: the ROIs actually scanned, in list
      order (previously sorted).
  - Log at the start: "Scanning ROIs <first> to <last> (<n> of <N>)".
    - `RoiScanSDTask._prepare_imaging()` logs "ZEN: set the number of
      acquisition loops to <n>" (n = ROIs scanned in this run), then runs
      `SDImagingMixin._prepare_imaging()` unchanged, which waits for ZEN
      "ready".
  - `parameters.yml`: `start_roi` (as given, stripped) and the positions of
    the ROIs scanned in this run only.
  - Module / class docstrings updated; the config examples had no resume
    option.
  - Test (offscreen; qudi-core 1.7.0 and 1.8.0): 22/22.
    - `RoiScanDummyTask` from the `dummy_config.cfg` entry, with the real
      `roi_logic` / `laser_control_logic` and a 5-ROI list:
      - `''` scans all 5 ROIs.
      - `'ROI_002'` and `' 3 '` scan the 3rd to the 5th ROI into a new folder,
        with the start log and metadata as above.
      - `'0'`, `'99'`, `'ROI_999'`, `'-1'` and `'2.5'` raise before any stage
        move, folder or hardware call.
      - An interrupt during ROI 4 (start `'2'`) runs the cleanup: stage back
        to the first ROI of the list, stage velocity restored.
    - `RoiScanSDTask` with a fake `TriggerLogic`: the ZEN loop count (3 for
      `''`, 2 for `'ROI_002'`) is logged before the ZEN-ready wait.
    - With `start_roi=''`, the roi / laser calls are identical, in the same
      order, to the previous file with `resume_from_roi=False`: a full run
      (23 calls) and an interrupt (20 calls).

- `tasks/psf_stack_opm.py` (2026-10-13): **timing instrumentation removed from
  the PSF task** (diagnosis done; the stage wait was fixed in the Tiger
  driver). Removed: `_TimingLog`, the `timing_log_enabled` option,
  `timing_log.csv` / `timing_summary.txt`, and every timing-only helper,
  attribute and import. `_cleanup` is one method again (same steps, same
  order, each protected on its own); `_acquire_plane(z_offset)` takes no timing
  ids. A plain progress line `PSF stack: galvo position i/N (V volts) done` is
  logged after each galvo position. The acquisition is unchanged: hardware
  call log identical to `main` over 15 scenarios (1090 calls). `OPM_config.cfg`
  did not set `timing_log_enabled`: no config change. 917 -> 644 lines.

- `tasks/psf_stack_opm.py` (2026-10-13): **z-only stage moves**. Every stage
  move in the run and in the cleanup is `move_stage((None, None, z))`: x and y
  are never commanded during the task. `x0` / `y0` are still read once at
  start and logged; the "stage has a z axis" check stays (fails before any
  hardware call).

- `tasks/psf_stack_opm.py` + `OPM_config.cfg` (2026-10-13): **PSF parameters
  from the experiment configurator**. The hard-coded class attributes
  (`galvo_start_v`, `galvo_stop_v`, `galvo_step_v`, `z_half_range_um`,
  `z_step_um`, `laser_lines`, `exposure_s`) and the `data_root` option are
  gone. New required option `user_config_path` (missing / `TO FILL` -> early,
  hardware-free error, like `metadata_template`); `metadata_template`,
  `camera_name`, `timing_log_enabled` stay options. At run start, before any
  hardware call, the YAML is loaded and checked (`experiment` must be
  `psf_stack`; missing key / wrong type -> error naming the file and the key):
  galvo start / stop / step; `num_z_planes` N (odd, >= 1, so the focus plane
  is acquired) and `z_step` (> 0) -> offsets `(k - (N-1)/2) * z_step`;
  `imaging_sequence` -> laser lines (string wavelengths accepted, repeats
  allowed, non-laser sources such as `Brightfield` refused); `exposure`;
  `save_path` (must exist) replaces `data_root`. The galvo-limit, laser,
  camera and stage checks still run on these values. The YAML is copied
  byte-for-byte into the run folder as `experiment_config.yaml`; the metadata
  `PSF` section records `experiment_config` (original path). Sequence, file
  names, CSV, GUI lock, timing log and cleanup unchanged. `OPM_config.cfg`:
  `psf_stack` options `data_root` -> `user_config_path`
  (`C:\Users\JB\qudi_files\qudi_task_config_files\psf_stack_task_opm.yaml`).

- `tasks/psf_stack_opm.py` (2026-10-13): **timing log** to find where the
  time goes before a hardware-triggered redesign. Instrumentation only - the
  acquisition sequence, files, checks and cleanup are unchanged.
  - `timing_log.csv` in the run folder (columns `timestamp, galvo_index,
    galvo_voltage_V, z_index, z_offset_um, line_index, wavelength_nm,
    intensity_pct, step, duration_ms`; `time.perf_counter()`, ms with 3
    decimals). Opened in append mode before the first hardware action, one
    row per completed step flushed immediately, `os.fsync()` after each plane,
    each galvo position and in cleanup, closed by the cleanup - nothing
    measured is lost on an interrupt or a crash.
  - Steps: `setup`, `cleanup` (per run); `galvo_set`, `open_writers`,
    `close_writers`, `write_metadata`, `write_csv_row` (per galvo position);
    `stage_move_cmd`, `stage_wait_idle`, `plane_total`, `plane_other` =
    plane_total minus the plane's measured steps (per plane);
    `laser_set_intensity`, `laser_enable`, `camera_snap`
    (`start_single_acquisition` only), `camera_get_image` (get + check +
    uint16), `laser_disable`, `tiff_write` (per laser_lines entry).
  - `timing_summary.txt` (end of run, or written by the cleanup marked "run
    interrupted" / "run stopped by an error"): run parameters, per step count
    / mean / median / min / max / total / % of run time, snap overhead per
    image (mean `camera_snap` - exposure), total run time, time per image,
    images per second; the same table is logged at info level. A progress
    line (mean `plane_total`, estimated time remaining) after each galvo
    position.
  - Class attribute `timing_log_enabled = True` (settable through the task
    `options:`); `False` -> nothing timed or written. A timing-file I/O
    error logs ONE error and switches timing off; the acquisition continues.
  - Only the task measures; `camera_logic` and the hardware are untouched.
- `tasks/psf_stack_opm.py` + `OPM_config.cfg` (2026-10-13): two changes
  after the first successful test on the OPM.
  - **Repeated laser lines**: the same wavelength may appear several times
    in `laser_lines` (e.g. `[(561, 10.0), (561, 50.0)]`, same sample at two
    powers); the duplicate-wavelength check is gone. TIFF writers, the frames
    returned by `_acquire_plane` and the z-loop writes are keyed by the
    entry's index, never by wavelength. File names
    `{index:02d}_{wavelength}nm_{intensity:g}pct.tif` (e.g.
    `00_561nm_10pct.tif`, `01_561nm_50pct.tif`), also used in log and error
    messages. `metadata.txt`: `laser_lines` / `laser_power_(%)` list every
    entry in order; `PSF > laser_order` lists the file names. CSV
    `laser_lines_nm` column: `wavelength@intensity` per entry, `;`-separated
    (`561@10;561@50`). The setup checks (line exists, allowed by the filter)
    run once per distinct wavelength.
  - **GUI lock during the run**: new connector `filter_wheel_logic`. Right
    after `_hardware_touched` is set, lasers off, then
    `disable_laser_actions`, `disable_camera_actions`,
    `disable_filter_actions`, `disable_tracking_mode`, `disable_roi_actions`
    (as in `roi_multicolour_scan_sd.py`). The cleanup re-enables the five as
    its last steps, each in its own try/except with `log.error`, also after
    an interrupt or an error. A failure before any hardware call locks and
    unlocks nothing. The live image still updates at each snap.
    `OPM_config.cfg`: `filter_wheel_logic: filter_wheel_logic` added under
    `psf_stack` > `connect:`.
- `tasks/photobleaching_sd.py` → `tasks/photobleaching.py` (2026-10-09,
  `git mv`, rename authorized by JB): one photobleaching task file for all
  setups. Shared code in `PhotoBleachingBase`; `PhotoBleachingSDTask` is the
  former `PhotoBleachingTask` (same YAML path, same start/end warnings, which
  stay on the SD class only). Per-setup differences are class attributes
  because qudi-core 1.7.0 does not pass task config options to ModuleTasks.
  `Spinning_disk_config.cfg`: the `photobleaching` entry now points to
  `qudi.tasks.photobleaching.PhotoBleachingSDTask` and no longer connects
  `trigger_logic` (the trigger modules and `trigger_logic` stay, the ROI
  scan task uses them). Behaviour changes:
  - **Illumination time in seconds** (the `* 60` conversion is gone).
    **YAMLs saved before this change hold minutes: re-save them from the
    configurator** (see Experiment configurator > Changed).
  - **Interruptible illumination**: the wait checks for an interrupt at
    least every 0.1 s (it was one blocking `sleep()`), so a stop from the
    Task Runner takes effect during illumination too; `_cleanup` then
    switches the lasers off.
  - **No shutter trigger**: removed the `trigger_logic` connector and the
    `trigger_celesta_shutter` pulse (only a test; on the SD the shutter TTL
    cable is disconnected by hand, covered by the warnings).
  - Dead code removed: `_wait_for_ready` / `_wait_for_done` (ZEN handshake,
    never called), the resume / ZEN text in the docstrings, unused
    `os` / `datetime` imports. The config path is logged at info level
    (was warning). Result key `imaged_rois` → `photobleached_rois`.
  - `_cleanup` keeps the same safe-state steps (first ROI, lasers off +
    intensities reset, idle velocity, ROI GUI actions back on, each in its
    own try/except). New: it does nothing if `_run` stopped before touching
    any hardware (e.g. the 'TO FILL' error), and it no longer raises if
    `_setup` failed (found by the test below).
- Verified offscreen against `qudi-core==1.7.0` (62/63 checks) and 1.8.0
  (63/63), with fake ROI/laser logic connected through `connect_modules` and
  the real `_run` / `_cleanup`: 2 ROIs × 0.3 s take 0.60 s (move → wait idle
  → lasers on → 0.3 s → lasers off, per ROI); an interrupt during a 10 s
  illumination switches the lasers off within ~50 ms; the RAMM 'TO FILL'
  error is raised with no hardware call at all; all classes have empty
  `call_parameters()` and exactly the `roi_logic` / `laser_logic`
  connectors; warnings only on SD and SD dummy; dummies override only
  `user_config_path`; all changed `.cfg` / `.yaml` files parse, and both
  configs pass qudi-core's config validation on 1.8.0. The one 1.7.0
  failure is `Spinning_disk_config.cfg`, which already failed before this
  change: its multi-module `trigger_logic` connections need qudi-core 1.8.0.
- `tasks/photobleaching.py`, `tasks/roi_multicolour_scan_sd.py`,
  `Spinning_disk_config.cfg`, `dummy_config.cfg` (2026-10-12): the YAML path
  of these tasks now comes from the config, through the task runner's new
  `options:` (see Task runner > Added), instead of being hard-coded per
  class. **Each microscope's `.cfg` must now set
  `options: user_config_path: ...` in the entry of every photobleaching /
  ROI-scan task it uses** - otherwise the task stops at run start with
  "user_config_path not set for task <class> — add `options:
  user_config_path: ...` to this task's entry in the config file", before
  touching any hardware (a `'TO FILL'` placeholder is refused the same way).
  - Photobleaching: `PhotoBleachingSDTask` and `PhotoBleachingRAMMTask`
    inherit `user_config_path = None`; the RAMM `'TO FILL'` default and the
    dummy classes `PhotoBleachingSDDummyTask` / `PhotoBleachingRAMMDummyTask`
    are removed - `dummy_config.cfg` keeps the entries
    `photobleaching_sd_dummy` / `photobleaching_ramm_dummy` but now uses the
    real SD / RAMM classes with the dummy paths as options. The SD
    start/end warnings are unchanged.
  - ROI scan (`RoiScanTask`): `user_config_path = None` with the same early
    error in `_run` (its `_cleanup` still restores stage velocity and ROI
    GUI actions afterwards, unchanged); the config path is logged at info
    level (was warning); docstring example updated to
    `options: user_config_path` (and to the real module and connector names).
  - `Spinning_disk_config.cfg`: `photobleaching` and `roi_multicolour_scan`
    get `options: user_config_path:` with exactly the paths removed from the
    code. `RAMM_config.cfg` unchanged (no laser logic there yet).
  - Verified against `qudi-core==1.7.0` and 1.8.0 with fake ROI / laser
    logic and the path given through options: 2 ROIs × 0.3 s take 0.60 s;
    an interrupt during illumination switches the lasers off within ~50 ms
    and cleanup completes; a missing or `'TO FILL'` path fails with the new
    message and no hardware call. Config validation: `dummy_config.cfg`
    passes on both versions, `Spinning_disk_config.cfg` on 1.8.0 (it
    already failed on 1.7.0 before this change - `trigger_logic`).

### Experiment configurator

#### Added

- `exp_configurator_gui.py`, `experiment_configurator_logic.py`,
  `opm/psf_stack.yaml` (2026-10-14): field `camera` (camera section) on the
  `select_camera_comboBox` / `Camera_Label` widgets of the `.ui`. The logic
  lists `camera_logic.get_available_cameras()` (empty without a camera logic:
  the combobox is then empty and disabled). For an experiment with the field
  and no camera yet, the first camera is selected (a single camera is shown
  and selected); the choice is saved under `camera` and selected again when a
  YAML is loaded. Hidden for experiments without the field. `psf_stack.yaml`:
  `camera` (visible, required).

- `exp_configurator_gui.py` + `experiment_configurator_logic.py` (2026-10-13):
  new **Galvo section** (`galvo`): fields `galvo_start`, `galvo_stop`,
  `galvo_step` (V) mapped to `galvo_settings_Label` and the
  `galvo_start/stop/step_Label` / `_DSpinBox` widgets added by JB in
  `ui_exp_configurator.ui`; `set_visibility_galvo_settings`; logic slots
  `update_galvo_start/stop/step` (same style as `update_z_step`); spinbox
  `valueChanged` connected, values refreshed in `update_entries` (defaults
  0.0 / 0.0 / 0.1) and signal-blocked during refreshes. Definitions without
  galvo fields are unchanged.
- `custom_experiments_config/opm/psf_stack.yaml` (2026-10-13): experiment
  definition `psf_stack` for the OPM (output `psf_stack_task_opm.yaml`):
  galvo start / stop / step (1.0 / 2.0 / 0.1 V), `num_z_planes` (51),
  `z_step` (0.2 µm), `centered_focal_plane` (hidden, true),
  `imaging_sequence` (standard model), `exposure` (0.05 s), `save_path`
  (`default_from: default_path_imagedata`). Sections galvo, camera, imaging,
  scan, save.
- `OPM_config.cfg` (2026-10-13): `experiments_configurator_logic` (camera,
  laser and filter logic connected; definitions from
  `custom_experiments_config\opm\`; `psf_stack.yaml`; `tif`; `D:\DATA`) and
  `experiments_configurator_gui` (`default_path: C:\Users\JB\qudi_files`).

- Moved the ZEN-specific controls into their own dock widget (2026-10-05).
  Context: JB is bringing two new microscopes onto qudi-core (an OPM
  light-sheet setup and a fly-training arena, the latter on hold for now)
  and asked how to keep `ui_exp_configurator.ui`'s single shared form from
  getting harder to maintain as more microscope-specific fields accumulate.
  Looked at the real configs (`OPM_config.cfg`, `RAMM_config.cfg`,
  `camera_interfuse.py`) before proposing anything: the Experiment
  Configurator isn't wired into OPM or RAMM yet, OPM's two cameras go
  through `CameraInterfuse` as a one-at-a-time *selector* (not simultaneous
  dual-camera settings, so no new per-camera fields are needed there), and
  no galvo-scan hardware exists yet - so there was nothing concrete to add
  for OPM this round. What *is* real today is that `Zen_saving_folder_*`,
  `Autofocus_security_Label`, `reference_image_folder_Label`,
  `reference_images_*` and `Correlation_threshold_Label`/
  `Zen_correlation_DSpinBox` are already exclusively used by the ZEN/
  Zeiss-driven spinning-disk Hi-M epifluorescence experiment, just sitting
  as ordinary rows in the single `gridLayout` alongside every generic
  field. Agreed with JB to do this relocation first, as the safe template
  for grouping future microscope-specific fields by function (e.g. a later
  "camera selection" or "galvo scan" dock for OPM) instead of forking the
  `.ui` file per microscope.
  - `ui_exp_configurator.ui`: added a `QDockWidget`
    (`zen_autofocus_saving_DockWidget`, titled "ZEN autofocus & saving",
    docked right, movable/floatable but not closable) and moved those 9
    widgets into its own small `QGridLayout`, unchanged (same object
    names, same properties) - just relocated out of `formWidget`'s grid.
  - `exp_configurator_gui.py`: no change was needed to relocate the
    widgets themselves - `FIELD_WIDGETS`, `_set_named_widgets_visible` and
    every `on_activate()` signal connection already address widgets purely
    by object name, never by grid position. The one thing a dock needs
    that a plain grid row doesn't: something to collapse the dock itself
    to nothing when none of its fields apply (otherwise it would sit on
    screen as an empty panel). Added a generic `_sync_dock_widgets_visibility()`
    that, for every `QDockWidget` under `mainWindow`, shows it iff any of
    its own field widgets (excluding its internal content wrapper - see
    below) ended up visible; called at the end of `_hide_experiment_form()`
    and at the end of `apply_experiment_definition()`. Generic on purpose:
    a future dock needs no new wiring here, just `FIELD_SECTIONS`/
    `FIELD_WIDGETS` entries as usual.
  - Verified: the edited `.ui` parses as valid XML with the same 70 field
    widgets plus the one new dock and its one content wrapper, no
    duplicates, nothing lost (checked programmatically by diffing widget
    names). `py_compile` on the edited GUI module. Built a standalone
    simulation importing the real `exp_configurator_gui.py` (stubbing the
    `qtpy`/`qudi.core` imports, not installed in this environment) against
    a fake widget tree with faithful `isHidden()`/`isVisible()` semantics,
    then ran all 38 real experiment-definition YAML files in the repo
    through `apply_experiment_definition()`: zero exceptions, zero
    "widget not found" warnings, and the ZEN dock came out visible only
    for the two experiments that actually declare ZEN fields
    (`spinning_disk/him_epi.yaml`, `dummy/him_epi_sd.yaml`), hidden for
    the other 36. That test caught a real bug before it shipped: the
    dock's own content-wrapper widget (the implicit `QWidget` `uic.loadUi`
    sets as `QDockWidget.widget()`) is never explicitly hidden by
    anything, so the first version of the visibility check always saw it
    as "visible" regardless of the actual field widgets inside - fixed by
    excluding `dock.widget()` from the check.
  - Not done yet, by design: no new fields were added for OPM (camera
    selection, galvo scan) or the fly arena - this round was only the ZEN
    relocation JB asked to go ahead with. `experiments_configurator_logic`/
    `experiments_configurator_gui` still aren't wired into `OPM_config.cfg`
    or `RAMM_config.cfg` at all.

#### Changed

- `gui/experiments_setup/ui_exp_configurator.ui` (2026-10-09): the
  illumination time is now entered in seconds, matching the photobleaching
  task and the experiment definitions (`unit: s`). Label "Illumination time
  (min)" → "Illumination time (s)", `illumination_time_DSpinBox` maximum
  100 → 3600 (1 h; still 1 decimal). Minimal XML edit (two values), no
  Designer re-save. **Photobleaching YAMLs saved before this change hold the
  time in minutes and must be re-saved from the configurator** (5 would now
  mean 5 s).

#### Fixed

- `exp_configurator_gui.py` (2026-10-13): **ZEN section after the ZEN dock
  removal** in `ui_exp_configurator.ui`. `set_visibility_ZEN_security_settings`
  referenced `Autofocus_security_Label`, which no longer exists; since every
  definition hides all sections first, selecting ANY experiment raised
  `AttributeError`. The header is now `zen_settings_Label`; the ZEN
  saving-folder field (`zen_saving_path`) moved from the "save" to the
  "zen_security" section, and the three hard-coded `Zen_saving_folder_*`
  lines left `set_visibility_save_settings`. The ZEN section now shows / hides
  header, reference images, correlation threshold and saving folder together.
  Checked on all SD, RAMM, PALM and dummy definitions: no ZEN widget unless a
  ZEN field is declared. `_sync_dock_widgets_visibility` kept (no-op without
  docks). The uncommitted widget renames in the `.ui` (galvo widgets,
  `zen_settings_Label`) are part of this change.

- `logic/experiment_configurator_logic.py` (2026-10-01): `ExpConfigLogic.on_activate()`
  built `self.lasers` (the list backing the imaging-sequence editor's
  `laser_ComboBox`, see `gui/experiments_setup/exp_configurator_gui.py`) from
  every key of `laser_control_logic`'s `laser_dict`, regardless of each
  entry's `allowed` flag - so the combo box offered every wavelength the
  laser source supports, not only the ones the configured dichroic actually
  allows (`optical_path['dichroic_allowed_wavelengths_nm']`). Found by JB
  while setting up the imaging sequence on the OPM. `basic_imaging_gui.py`'s
  own laser selector already filtered on `laser_dict[...]['allowed']` - this
  fix makes `self.lasers` do the same, so both of `laser_ComboBox`'s
  population sites (the general configuration form and the per-experiment
  imaging-sequence editor, both of which just read `self._exp_logic.lasers`)
  are fixed by the one change. Verified with a new mock test
  (`t15_laser_combobox_fix.py`, loading the real
  `experiment_configurator_logic.py`): `lasers` only includes the allowed
  wavelengths, and stays an empty list when no laser logic is connected.
- Standardized the generated/loaded experiment task-config files on `.yaml`
  (2026-10-02): JB flagged that these files were being saved as `.yml`
  while he's now consistently using `.yaml`. Root cause: every
  `output_filename:` field in the experiment-definition files under
  `custom_config/custom_experiments_config/{spinning_disk,dummy}/` (the
  filename `ExpConfigLogic.save_to_exp_config_file()` writes to when the
  Experiment Configurator's "Save" button is used) ended in `.yml`, while
  the GUI's own "Save copy"/"Load experiment configuration" dialogs
  (`exp_configurator_gui.py`) filter on `'yaml files (*.yaml)'` - so a
  normally-saved file wouldn't show up by default in the Open dialog.
  Changed the extension (content and filename stem otherwise untouched) in
  all 22 definition files affected: 6 under `spinning_disk/` (2 of them -
  `him_epi.yaml`, `roi_multicolour_scan.yaml` - are the ones actually
  enabled in `Spinning_disk_config.cfg` today) and 16 under `dummy/` (12 of
  them enabled in `dummy_config.cfg`); `sequential_injections.yaml` and
  `him_ramm.yaml`/`him.yaml` were already `.yaml` and left alone. Also
  updated the matching `user_config_path` class-attribute default in each
  active task to agree with the file its own experiment definition now
  points to: `roi_multicolour_scan_sd.py` (`RoiScanTask`,
  `roi_multicolor_scan_task_sd.yml` -> `.yaml`) and `photobleaching_sd.py`
  (`PhotoBleachingTask`, new this round - `photobleaching_task_sd.yml` ->
  `.yaml`), both now wired into `Spinning_disk_config.cfg`'s
  `module_tasks:`. Picked up mid-fix that JB had, in parallel, renamed
  `roi_multicolour_scan_sd_task.py` to `roi_multicolour_scan_sd.py` and
  already applied the `resume` -> `resume_from_roi` rename discussed
  earlier today himself (plus two new `_cleanup()` lines resetting the
  laser's external-trigger flag and cached intensities) - re-staged
  everything fresh before editing so this fix lands on top of his changes
  rather than clobbering them. Left `ramm/` and `palm/`
  experiment-definition files alone for now: `experiments_configurator_logic`
  isn't wired into `RAMM_config.cfg` or `OPM_config.cfg` yet, so those
  files aren't loaded by anything at the moment - same fix is trivial to
  apply there once that part of the migration happens. Also NOT touched:
  the legacy-style `HiM_imaging_SD.py`, `HiM_imaging_RAMM.py`,
  `ROI_multicolour_imaging_SD.py`, `ROI_multicolour_imaging_RAMM.py` still
  reference `.yml` in places, but none of them are wired into any active
  `module_tasks` config right now, and most of their `.yml` references are
  write-once output/metadata files rather than loaded configuration.
  Verified: each of the 22 YAML edits is a single-line, single-character
  diff (confirmed file-by-file); both task-file edits verified by a direct
  diff (one line each, extension only) plus `py_compile`
  - a literal default-value change like this has no behavior to exercise
  beyond that.

**TODO (tracked, updated 2026-09-29):**

*ROI scan task / DAQ - blocks running on real spinning-disk hardware:*
- ~~Implement real digital I/O in `MccDAQ`~~ - completed 2026-09-29 using
  the documented `uldaq` DIO API. Syntax and interface contract checks
  pass, but `uldaq` and the USB-3104 are not available in the development
  environment, so hardware verification remains open.
- The current `Spinning_disk_config.cfg` has named ZEN trigger tasks configured
  with the channel assignments supplied by JB, and the SD ROI task now uses
  separate output and input interfaces. Add/verify the `logic:` and
  `task_runner:` connections for this task and validate the actual wiring and
  pulse timing on the spinning-disk hardware. The `DaqTriggerSync` combined
  interfuse remains available to existing configurations.
- ~~Decide whether the one-time "ZEN ready" handshake is actually needed for
  JB's workflow~~ - resolved 2026-09-28: yes, keep it (see Tasks section
  above).

*Cameras - real-hardware verification, updated 2026-09-28:*
- ~~Confirm the `reset_rois()` "New ROI overlaps existing ROI" fix
  (2026-09-22) works on real hardware~~ - confirmed by JB on both the Kinetix
  and the ORCA (`docs/test_plan.md`); everything else in the multi-camera/
  ROI/saving checklist passed too, except the two bugs below, found in the
  same round.
- Re-confirm on real Kinetix hardware that the full-sensor reset now
  measures exactly 3200x3200 (was 3199x3199) - fixed above (see Cameras >
  Fixed), mock-tested, but not yet re-checked on the instrument.
- Re-confirm the multi-camera selector now shows the configured
  `camera_name` (e.g. `widefield_camera` / `opm_camera_1`) instead of the
  cryptic hardware string - also fixed above, not yet re-checked on the
  instrument.
- ROI orientation preserved after a reset - not explicitly reported back
  yet, still open.

*Other, not yet started:*
- Apply the same checkpoint/resume/exception-based-interrupt design to
  `HiM_imaging_SD.py` once the ROI task above is validated on real or dummy
  hardware, extending it to hybridization/photobleaching step-level and
  per-ROI resume (skip completed injection steps except the last
  imaging-buffer step, which is always redone; skip already-imaged ROIs),
  per the design discussed with JB.
- Fix the `self.enabled` / `self._enabled` bug in
  `laser_control_logic.stop_laser_output()` noted above.
