from himena_builtins.qt.widgets.text import QTextEdit
from himena_relion._utils import get_pipeline_widgets, read_or_show_job
from himena.widgets import current_instance


class QProjectNoteTextEdit(QTextEdit):
    __himena_widget_id__ = "himena-relion:QProjectNoteTextEdit"
    __himena_display_name__ = "Text Editor for Project Notes"

    def default_is_clickable(self, part: str) -> bool:
        return super().default_is_clickable(part) or _is_jobxxx(part)

    def default_clicked_action(self, part: str) -> bool:
        if super().default_clicked_action(part):
            return True
        ui = current_instance()
        if _is_jobxxx(part) and (widget := get_pipeline_widgets(ui)):
            for info in widget._pipeline().iter_nodes():
                if info.path.resolve().stem == part:
                    widget.center_on_item(info.path)
                    read_or_show_job(ui, widget._relion_project_dir / info.path)
                    return True
        return False


def _is_jobxxx(part: str) -> bool:
    return part.startswith("job") and part[3:].isdigit()
