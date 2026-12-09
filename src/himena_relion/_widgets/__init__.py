from himena import StandardType
from himena.plugins import register_widget_class
from himena_relion.consts import Type
from himena_relion._widgets._main import register_job, QRelionJobWidget
from himena_relion._widgets._widgets_external import QExternalJobView
from himena_relion._widgets._job_widgets import (
    JobWidgetBase,
    QJobScrollArea,
    QRelionNodeItem,
)
from himena_relion._widgets._view_nd import (
    Q2DSimpleViewer,
    Q2DViewer,
    Q3DViewer,
    Q3DTomogramViewer,
    Q3DLocalResViewer,
    Q2DFilterWidget,
    QLowpassParamWidget,
)
from himena_relion._widgets._spinbox import QIntWidget, QIntChoiceWidget
from himena_relion._widgets._plot import QPlotCanvas
from himena_relion._widgets._misc import (
    spacer_widget,
    QMoreActionButton,
    QMicrographListWidget,
    QImageViewTextEdit,
    QNumParticlesLabel,
    QSymmetryLabel,
    QOptimiserInfoTextEdit,
)
from himena_relion._widgets._job_edit import QJobScheduler
from himena_relion._widgets._trash_widget import QTrashWidget
from himena_relion._widgets._text_edit import QProjectNoteTextEdit

__all__ = [
    "register_job",
    "JobWidgetBase",
    "QJobScrollArea",
    "QPlotCanvas",
    "Q2DViewer",
    "Q2DSimpleViewer",
    "Q3DViewer",
    "Q3DTomogramViewer",
    "Q3DLocalResViewer",
    "Q2DFilterWidget",
    "QLowpassParamWidget",
    "QIntWidget",
    "QIntChoiceWidget",
    "QRelionJobWidget",
    "QRelionNodeItem",
    "QJobScheduler",
    "QMicrographListWidget",
    "QImageViewTextEdit",
    "QNumParticlesLabel",
    "QMoreActionButton",
    "QSymmetryLabel",
    "QTrashWidget",
    "QOptimiserInfoTextEdit",
    "QProjectNoteTextEdit",
    "spacer_widget",
]

register_widget_class(Type.RELION_JOB, QRelionJobWidget)
register_widget_class(StandardType.IMAGE, Q3DViewer, priority=0)
register_widget_class(StandardType.TEXT, QProjectNoteTextEdit, priority=0)

register_job("relion.external")(QExternalJobView)
