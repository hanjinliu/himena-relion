from __future__ import annotations
from pathlib import Path
import logging
import numpy as np
from qtpy import QtWidgets as QtW, QtCore
from starfile_rs import read_star
from superqt.utils import thread_worker
from himena_relion._widgets import (
    QJobScrollArea,
    Q2DViewer,
    Q3DTomogramViewer,
    Q2DFilterWidget,
    register_job,
    QMicrographListWidget,
)
from himena_relion import _job_dir
from himena_relion._image_readers import ArrayFilteredView
from himena_relion._widgets._plot import QPlotCanvas
from himena_relion._widgets._shared.resizer import QResizer
from himena_relion.consts import YES, NO
from himena_relion._job_class import continue_job_now

_LOGGER = logging.getLogger(__name__)

TOMO_VIEW_MIN_HEIGHT = 480
TXT_OR_DIR = [".out", ".err", ".star", ""]


@register_job("relion.reconstructtomograms", is_tomo=True)
class QTomogramViewer(QJobScrollArea):
    def __init__(self, job_dir: _job_dir.JobDirectory):
        super().__init__()
        self._job_dir = job_dir

        self._filter_widget = Q2DFilterWidget(bin_default=1)
        self._viewer = Q2DViewer()
        self._viewer.setMinimumHeight(TOMO_VIEW_MIN_HEIGHT)
        self._resizer = QResizer(self._viewer)
        self._tomo_list = QMicrographListWidget(["Tomogram", "Type"])
        self._tomo_list.current_changed.connect(self._on_tomo_changed)

        self._layout.setSpacing(2)
        self._layout.addWidget(QtW.QLabel("<b>Tomogram Z slice</b>"))
        self._layout.addWidget(self._tomo_list)
        self._layout.addWidget(self._filter_widget)
        self._layout.addWidget(self._viewer)
        self._layout.addWidget(self._resizer)
        self._filter_widget.value_changed.connect(self._viewer.redraw)
        self._is_split = False

    def on_job_updated(self, job_dir: _job_dir.JobDirectory, path: str):
        """Handle changes to the job directory."""
        fp = Path(path)
        is_new_tomo = fp.parent.name == "tomograms" and fp.suffix == ".mrc"
        if fp.name.startswith("RELION_JOB_") or is_new_tomo:
            self.initialize(job_dir)
            _LOGGER.debug("%s Updated", job_dir.job_number)

    def _has_tomogram_splits(self, job_dir: _job_dir.JobDirectory) -> bool:
        return job_dir.get_job_param("generate_split_tomograms", default=NO) == YES

    def _get_binned_angpix(self, job_dir: _job_dir.JobDirectory) -> float:
        return float(job_dir.get_job_param("binned_angpix"))

    def initialize(self, job_dir: _job_dir.JobDirectory):
        """Initialize the viewer with the job directory."""
        items: list[tuple[str, ...]] = []
        job_dir = self._job_dir

        self._is_split = self._has_tomogram_splits(job_dir)
        self._filter_widget.set_image_scale(self._get_binned_angpix(job_dir))
        for p in job_dir.path.joinpath("tomograms").glob("*.mrc"):
            if self._is_split:
                if p.stem.endswith("_half2"):
                    continue
                elif p.stem.endswith("_half1"):
                    # strip off "rec_" prefix and "_half1" suffix
                    items.append((p.stem[4:-6], "half tomograms"))
            else:
                # strip off "rec_" prefix
                items.append((p.stem[4:], "full tomogram"))
        items.sort(key=lambda x: x[0])
        self._tomo_list.set_choices(items)
        if len(items) == 0:
            self._viewer.clear()
            self._filter_widget.set_label_text("")
        elif len(items) == 1:
            self._viewer.auto_fit()

    def _on_tomo_changed(self, texts: tuple[str, ...]):
        """Update the viewer when the selected tomogram changes."""
        job_dir = self._job_dir
        text = texts[0]
        if self._is_split:
            mrc_path1 = job_dir.path / "tomograms" / f"rec_{text}_half1.mrc"
            mrc_path2 = job_dir.path / "tomograms" / f"rec_{text}_half2.mrc"
            tomo_view = ArrayFilteredView.from_mrc_splits([mrc_path1, mrc_path2])
            ok = mrc_path1.exists() or mrc_path2.exists()
        else:
            mrc_path = job_dir.path / "tomograms" / f"rec_{text}.mrc"
            tomo_view = ArrayFilteredView.from_mrc(mrc_path)
            ok = mrc_path.exists()
        if ok:
            tomo_view.try_memmap()
            self._viewer.set_array_view(
                tomo_view.with_filter(self._filter_widget.apply),
                self._viewer._last_clim,
            )
            shape = (tomo_view.num_slices(),) + tomo_view.get_shape()
            scale = tomo_view.get_scale()
            self._filter_widget.set_label_text(f"{shape} {scale:.2f} Å/pix")


@register_job("relion.denoisetomo", is_tomo=True)
def denoise_tomogram_viewer(job_dir: _job_dir.JobDirectory):
    if job_dir.get_job_param("do_cryocare_train", default=NO) == YES:
        return QDenoiseTrainViewer(job_dir)
    else:
        return QDenoiseTomogramViewer(job_dir)


_MODEL_GZ = "denoising_model.tar.gz"


class QDenoiseTrainViewer(QJobScrollArea):
    def __init__(self, job_dir: _job_dir.JobDirectory):
        super().__init__()
        layout = self._layout
        self._canvas_loss = QPlotCanvas(self)
        self._canvas_mae = QPlotCanvas(self)
        self._canvas_mse = QPlotCanvas(self)
        layout.addWidget(QtW.QLabel("<b>&#9679; Loss</b>"))
        layout.addWidget(self._canvas_loss)
        layout.addWidget(QtW.QLabel("<b>&#9679; Mean Absolute Error (MAE)</b>"))
        layout.addWidget(self._canvas_mae)
        layout.addWidget(QtW.QLabel("<b>&#9679; Mean Squared Error (MSE)</b>"))
        layout.addWidget(self._canvas_mse)

    def on_job_updated(self, job_dir: _job_dir.JobDirectory, path: str):
        fp = Path(path)
        if fp.name.startswith("RELION_JOB_") or fp.name == _MODEL_GZ:
            self.initialize(job_dir)
            _LOGGER.debug("%s Updated", job_dir.job_number)

    def initialize(self, job_dir: _job_dir.JobDirectory):
        import tarfile
        import pickle

        denoising_model = job_dir.path / _MODEL_GZ
        if not denoising_model.exists():
            self._canvas_loss.clear()
            self._canvas_mae.clear()
            self._canvas_mse.clear()
            return

        # NOTE: CryoCARE output training history as a pickle file named "history.dat"
        with tarfile.open(denoising_model) as tar:
            hist_dat = tar.extractfile("denoising_model/history.dat")
            if hist_dat is not None:
                history = pickle.load(hist_dat)

        self._canvas_loss.plot_cryocare_train(history, ycol="loss")
        self._canvas_mae.plot_cryocare_train(history, ycol="mae")
        self._canvas_mse.plot_cryocare_train(history, ycol="mse")

    def widget_added_callback(self):
        self._canvas_loss.widget_added_callback()
        self._canvas_mae.widget_added_callback()
        self._canvas_mse.widget_added_callback()


class QDenoiseTomogramViewer(QJobScrollArea):
    def __init__(self, job_dir: _job_dir.JobDirectory):
        super().__init__()
        self._job_dir = job_dir

        self._viewer = Q2DViewer()
        self._viewer.setMinimumHeight(TOMO_VIEW_MIN_HEIGHT)
        self._resizer = QResizer(self._viewer)
        self._tomo_list = QMicrographListWidget(["Tomogram", "Type"])
        self._tomo_list.current_changed.connect(self._on_tomo_changed)
        self._layout.setSpacing(2)
        self._layout.addWidget(QtW.QLabel("<b>&#9679; Denoised tomogram Z slice</b>"))
        self._layout.addWidget(self._tomo_list)
        self._layout.addWidget(self._viewer)
        self._layout.addWidget(self._resizer)

    def on_job_updated(self, job_dir: _job_dir.JobDirectory, path: str):
        """Handle changes to the job directory."""
        fp = Path(path)
        if fp.name.startswith("RELION_JOB_") or fp.suffix not in TXT_OR_DIR:
            self.initialize(job_dir)
            _LOGGER.debug("%s Updated", job_dir.job_number)

    def initialize(self, job_dir: _job_dir.JobDirectory):
        """Initialize the viewer with the job directory."""
        self._job_dir = job_dir
        items = [
            (p.stem[4:], "Denoised")
            for p in job_dir.path.joinpath("tomograms").glob("*.mrc")
        ]
        items.sort(key=lambda x: x[0])
        self._tomo_list.set_choices(items)
        if len(items) == 0:
            self._viewer.clear()
        elif len(items) == 1:
            self._viewer.auto_fit()

    def _on_tomo_changed(self, texts: tuple[str, ...]):
        """Update the viewer when the selected tomogram changes."""
        job_dir = self._job_dir
        text = texts[0]
        mrc_path = job_dir.path / "tomograms" / f"rec_{text}.mrc"
        if mrc_path.exists():
            tomo_view = ArrayFilteredView.from_mrc(mrc_path)
            self._viewer.set_array_view(tomo_view, self._viewer._last_clim)
        else:
            _LOGGER.info("Denoised tomogram file not found: %s", mrc_path)


@register_job("relion.picktomo", is_tomo=True)
class QPickViewer(QJobScrollArea):
    def __init__(self, job_dir: _job_dir.PickJobDirectory):
        super().__init__()
        self._job_dir = job_dir

        self._viewer = Q3DTomogramViewer()
        self._viewer.setMinimumHeight(TOMO_VIEW_MIN_HEIGHT)
        self._resizer = QResizer(self._viewer)
        self._worker = None
        self._current_info: _job_dir.TomogramInfo | None = None
        self._filter_widget = Q2DFilterWidget()
        self._filter_widget._bin_factor.setText("1")
        self._tomo_list = QMicrographListWidget(["Tomogram", "Annotations"])
        self._tomo_list.current_changed.connect(self._on_tomo_changed)
        self._layout.setSpacing(2)
        header = QtW.QHBoxLayout()
        self._continue_btn = QtW.QPushButton("Continue Picking")
        self._continue_btn.setFixedWidth(104)
        self._continue_btn.setToolTip("Continue picking particles")
        self._continue_btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self._continue_btn.clicked.connect(self._on_continue_picking)
        header.addWidget(QtW.QLabel("<b>&#9679; Picked particles with XY slice</b>"))
        header.addWidget(self._continue_btn)
        self._layout.addLayout(header)
        self._layout.addWidget(self._tomo_list)
        self._layout.addWidget(self._filter_widget)
        self._layout.addWidget(self._viewer)
        self._layout.addWidget(self._resizer)

    def _on_continue_picking(self):
        continue_job_now(self._job_dir)

    def on_job_updated(self, job_dir: _job_dir.PickJobDirectory, path: str):
        """Handle changes to the job directory."""
        fp = Path(path)
        if fp.name.startswith("RELION_JOB_") or fp.suffix not in TXT_OR_DIR:
            self.initialize(job_dir)
            _LOGGER.debug("%s Updated", job_dir.job_number)

    def initialize(self, job_dir: _job_dir.PickJobDirectory):
        """Initialize the viewer with the job directory."""
        self._job_dir = job_dir
        annot_dir = job_dir.path / "annotations"
        items: list[tuple[str, str]] = []
        for info in job_dir.iter_tomogram():
            tomo_name = info.tomo_name
            annot_files = list(annot_dir.glob(f"{tomo_name}_*.star"))
            if annot_files:
                annot_path = annot_files[0]
                units = annot_path.stem[len(tomo_name) + 1 :]
                loop = read_star(annot_path).first().trust_loop()
                if units == "filaments":
                    # filament vertices are labeled with rlnTomoManifoldIndex
                    n_annot = loop.to_polars()["rlnTomoManifoldIndex"].n_unique()
                else:
                    n_annot = len(loop)
                items.append((info.tomo_name, f"{n_annot} {units}"))
            else:
                items.append((info.tomo_name, "0"))
        self._tomo_list.set_choices(items)
        if len(items) == 0:
            self._viewer.clear()

    def _on_tomo_changed(self, texts: tuple[str, ...]):
        """Update the viewer when the selected tomogram changes."""
        self.window_closed_callback()
        self._worker = self._read_items(texts[0])
        self._start_worker()

    @thread_worker
    def _read_items(self, text: str):
        # first clear points
        yield self._viewer.set_points, np.empty((0, 3), dtype=np.float32)
        for info in self._job_dir.iter_tomogram():
            if info.tomo_name == text:
                break
        else:
            return
        tomo_view = info.read_tomogram(self._job_dir.relion_project_dir)
        self._filter_widget.set_image_scale(info.tomo_pixel_size)
        yield self._set_tomo_view, tomo_view.with_filter(self._filter_widget.apply)
        if getter := info.get_particles:
            point_df = getter()
            cols = [f"rlnCenteredCoordinate{x}Angst" for x in "ZYX"]
            points = point_df.select(cols).to_numpy() / info.tomo_pixel_size
            sizes = np.array(info.tomo_shape, dtype=np.float32) / info.tomogram_binning
            center = (sizes - 1) / 2
            bin_factor = int(self._filter_widget._bin_factor.text() or "1")
            points_processed = (points + center[np.newaxis]) / bin_factor
            yield self._viewer.set_points, points_processed
            shape = info.tomo_shape
            scale = info.tomo_pixel_size
            yield self._filter_widget.set_label_text, f"{shape} {scale:.2f} Å/pix"
        self._worker = None

    def _set_tomo_view(self, tomo_view: ArrayFilteredView):
        self._viewer.set_array_view(
            tomo_view,
            self._viewer._last_clim,
            update_now=False,
        )
        self._viewer.auto_fit()
