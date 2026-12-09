from __future__ import annotations

import shutil
from typing import TYPE_CHECKING
from contextlib import nullcontext, suppress, AbstractContextManager
from himena import MainWindow, WidgetDataModel
from himena.exceptions import Cancelled
from himena._descriptors import SaveToPath
from himena.plugins import register_function
from himena_relion.consts import Type, MenuId, DEFAULT_PIPELINE_STAR
from himena_relion.io import _impl
from himena_relion._utils import get_pipeline_widgets, open_url, write_text_lf

if TYPE_CHECKING:
    from himena_relion._job_dir import JobDirectory


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/file"],
    types=[Type.RELION_JOB],
    title="Open job.star as text",
    command_id="himena-relion:open-job-star",
)
def open_relion_job_star(ui: MainWindow, model: WidgetDataModel):
    """Openthe job.star file of this RELION job as text."""
    job_dir = assert_job(model)
    return _impl.open_relion_job_star(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/file"],
    types=[Type.RELION_JOB],
    title="Open job_pipeline.star as text",
    command_id="himena-relion:open-job-pipeline-star",
)
def open_relion_job_pipeline_star(ui: MainWindow, model: WidgetDataModel):
    """Open the job_pipeline.star file of this RELION job as text."""
    job_dir = assert_job(model)
    return _impl.open_relion_job_pipeline_star(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/job"],
    types=[Type.RELION_JOB],
    title="Gentle clean",
    command_id="himena-relion:gentle-clean",
)
def gentle_clean_relion_job(ui: MainWindow, model: WidgetDataModel):
    """Perform a gentle clean of this RELION job."""
    job_dir = assert_job(model)
    return _impl.gentle_clean_relion_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/job"],
    types=[Type.RELION_JOB],
    title="Harsh clean",
    command_id="himena-relion:harsh-clean",
)
def harsh_clean_relion_job(ui: MainWindow, model: WidgetDataModel):
    """Perform a harsh clean of this RELION job."""
    job_dir = assert_job(model)
    return _impl.harsh_clean_relion_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/job"],
    types=[Type.RELION_JOB],
    title="Mark As Finished",
    command_id="himena-relion:mark-as-finished",
)
def mark_as_finished_relion_job(model: WidgetDataModel):
    """Mark this RELION job as finished."""
    job_dir = assert_job(model)
    return _impl.mark_as_finished(job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS, "/model_menu/job"],
    types=[Type.RELION_JOB],
    title="Mark As Failed",
    command_id="himena-relion:mark-as-failed",
)
def mark_as_failed_relion_job(model: WidgetDataModel):
    """Mark this RELION job as failed."""
    job_dir = assert_job(model)
    return _impl.mark_as_failed(job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS],
    types=[Type.RELION_JOB],
    title="Abort",
    command_id="himena-relion:abort-job",
    group="07-job-operation",
)
def abort_relion_job(ui: MainWindow, model: WidgetDataModel):
    """Abort this RELION job."""
    job_dir = assert_job(model)
    return _impl.abort_relion_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS],
    types=[Type.RELION_JOB],
    title="Overwrite ...",
    command_id="himena-relion:overwrite-job",
    group="07-job-operation",
)
def overwrite_relion_job(ui: MainWindow, model: WidgetDataModel):
    """Overwrite this RELION job's parameters and execute again."""
    job_dir = assert_job(model)
    return _impl.overwrite_relion_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS],
    types=[Type.RELION_JOB],
    title="Clone ...",
    command_id="himena-relion:clone-job",
    group="07-job-operation",
)
def clone_relion_job(ui: MainWindow, model: WidgetDataModel):
    """Clone this RELION job.

    This will not immediately make a copy of the job directory, so it is different from
    the clone operation in cryoSPARC. Parameters from this job will be copied to the
    job runner widget to facilitate creating a new job with the same parameters.
    """
    job_dir = assert_job(model)
    return _impl.clone_relion_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS],
    types=[Type.RELION_JOB],
    title="Set Alias ...",
    command_id="himena-relion:set-job-alias",  # do NOT change this ID, used elsewhere.
    group="07-job-operation",
)
def set_job_alias(ui: MainWindow, model: WidgetDataModel):
    """Set alias for this RELION job."""
    job_dir = assert_job(model)
    return _impl.set_job_alias(ui, job_dir)


@register_function(
    menus=[MenuId.RELION_UTILS],
    types=[Type.RELION_JOB],
    title="Trash This job",
    command_id="himena-relion:trash-job",
    group="07-job-operation",
)
def trash_job(ui: MainWindow, model: WidgetDataModel):
    """Move this RELION job to trash."""
    job_dir = assert_job(model)
    return _impl.trash_job(ui, job_dir)


@register_function(
    menus=[MenuId.RELION],
    title="RELION Version Info",
    command_id="himena-relion:relion-version-info",
)
def relion_version_info(ui: MainWindow):
    """Show RELION version info."""
    from himena_relion._version import relion_version

    ver = relion_version()
    if "Copy" == ui.exec_choose_one_dialog(
        title="RELION Version",
        message=ver,
        choices=["Copy", "OK"],
    ):
        ui.set_clipboard(text=ver)


@register_function(
    menus=[MenuId.RELION],
    title="Start New RELION Project",
    command_id="himena-relion:start-new-project",
)
def start_new_project(ui: MainWindow):
    """Start a new RELION project under the selected directory."""
    text = "\n\ndata_pipeline_general\n\n_rlnPipeLineJobCounter       1\n"
    if path_dir := ui.exec_file_dialog("d", caption="Select Project Directory"):
        path = path_dir / DEFAULT_PIPELINE_STAR
        if path.exists():
            ui.show_notification(
                "Selected directory is already a RELION project. Opening existing file."
            )
        else:
            write_text_lf(path, text)
        ui.read_file(path)
    else:
        raise Cancelled


@register_function(
    menus=[MenuId.RELION],
    title="RELION Documentation",
    command_id="himena-relion:relion-documentation",
)
def open_relion_docs():
    """Open the RELION documentation in the default web browser."""
    open_url("https://relion.readthedocs.io/en/latest/")


@register_function(
    menus=[MenuId.RELION],
    title="Open Trash Directory",
    command_id="himena-relion:open-trash-directory",
)
def open_trash_directory(ui: MainWindow):
    """Open the trash directory of the current RELION project."""
    if cur_widget := get_pipeline_widgets(ui):
        relion_project_dir = cur_widget._relion_project_dir
        ui.read_file(relion_project_dir / "Trash", append_history=False)
    else:
        ui.show_notification("No RELION project is currently open.")


@register_function(
    menus=[MenuId.RELION],
    title="Open Project Note",
    command_id="himena-relion:open-project-note",
)
def open_project_note(ui: MainWindow):
    """Open and edit the project note file."""
    if cur_widget := get_pipeline_widgets(ui):
        relion_project_dir = cur_widget._relion_project_dir
        path = relion_project_dir / "project_note.txt"
        if not path.exists():
            path.touch()  # create an empty project_note.txt if it doesn't exist
        text = path.read_text()
        model = WidgetDataModel(
            value=text,
            type="text",
            title="Project Note",
            save_behavior_override=SaveToPath(path=path, ask_overwrite=False),
            force_open_with="himena-relion:QProjectNoteTextEdit",
        ).use_tab()
        ui.add_data_model(model)
    else:
        ui.show_notification("No RELION project is currently open.")


@register_function(
    menus=[],
    types=["relion_job.relion.pseudosubtomo"],
    title="Delete All Extracted Subtomograms",
    command_id="himena-relion:delete-all-subtomos",
    run_async=True,
)
def delete_all_subtomos(ui: MainWindow, model: WidgetDataModel):
    """Clean up all the extracted subtomograms."""
    job_dir = assert_job(model)
    dirs = list(job_dir.path.joinpath("Subtomograms").iterdir())
    if len(dirs) == 0:
        ui.show_notification("No subtomogram to delete.")
        return

    # cleanup causes a lot of file events, so we pause the watcher if possible.
    _context = _prep_context(ui)

    if ui.exec_choose_one_dialog(
        title="Delete all?",
        message="Are you sure you want to delete all the files/directories under "
        "`Subtomograms/`? This action cannot be undone.",
        choices=[("Yes, delete all", True), ("No, cancel", False)],
    ):
        with _context():
            for each_dir in dirs:
                shutil.rmtree(each_dir)


@register_function(
    menus=[],
    types=["relion_job.relion.aligntiltseries"],
    title="Delete All MRC Files",
    command_id="himena-relion:delete-all-aligntilts",
    run_async=True,
)
def delete_all_aligntilts(ui: MainWindow, model: WidgetDataModel):
    """Clean up all the mrc files used for tilt series alignment."""

    job_dir = assert_job(model)
    dirs = list(job_dir.path.joinpath("external").iterdir())
    if len(dirs) == 0:
        ui.show_notification("No subtomogram to delete.")
        return
    _context = _prep_context(ui)

    if ui.exec_choose_one_dialog(
        title="Delete mrc files?",
        message="Are you sure you want to delete all the mrc files under `external/`? "
        "This action cannot be undone.",
        choices=[("Yes, delete all", True), ("No, cancel", False)],
    ):
        with _context():
            for each_dir in dirs:
                for mrc in each_dir.iterdir():
                    if mrc.suffix == ".mrc":
                        mrc.unlink()


@register_function(
    menus=[],
    types=[
        "relion_job.relion.reconstructtomograms",
        "relion_job.relion.denoisetomopredict",
    ],
    title="Delete All Tomograms",
    command_id="himena-relion:delete-all-tomos",
    run_async=True,
)
def delete_all_tomograms(ui: MainWindow, model: WidgetDataModel):
    """Clean up all the reconstructed tomograms"""

    job_dir = assert_job(model)
    mrcs = [
        f for f in job_dir.path.joinpath("tomograms").iterdir() if f.suffix == ".mrc"
    ]
    if len(mrcs) == 0:
        ui.show_notification("No tomograms to delete.")
        return
    _context = _prep_context(ui)
    if ui.exec_choose_one_dialog(
        title="Delete all?",
        message="Are you sure you want to delete all the mrc files under "
        "`tomograms/`? This action cannot be undone.",
        choices=[("Yes, delete all", True), ("No, cancel", False)],
    ):
        with _context():
            for mrc in mrcs:
                mrc.unlink()


def assert_job(model: WidgetDataModel) -> JobDirectory:
    from himena_relion._job_dir import JobDirectory

    value = model.value
    if not isinstance(value, JobDirectory):
        raise TypeError(f"Expected JobDirectory object, got {type(value)}")
    return value


def _prep_context(ui: MainWindow) -> AbstractContextManager:
    from himena_relion._widgets import QRelionJobWidget

    _context = nullcontext
    with suppress(Exception):
        if isinstance(job_widget := ui.current_window.widget, QRelionJobWidget):
            _context = job_widget.pause_watcher
    return _context
