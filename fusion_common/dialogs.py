from __future__ import annotations

import contextlib
import importlib.resources
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from fusion_common.splash import (
    _LOG_STORE,
    ANALYSIS_ICON_BG,
    render_app_icon_pixmap,
    resolve_ui_icon,
)

if TYPE_CHECKING:
    from pathlib import Path


def _copy_with_feedback(
    btn: QPushButton,
    text: str,
    default_label: str,
    reset_ms: int = 1500,
) -> None:
    """Копирует текст в буфер обмена и временно показывает подтверждение на кнопке."""
    QApplication.clipboard().setText(text)
    btn.setText("Скопировано")

    def _restore() -> None:
        with contextlib.suppress(RuntimeError):
            btn.setText(default_label)

    QtCore.QTimer.singleShot(reset_ms, _restore)


class FusionAboutDialog(QDialog):
    """Единое окно 'О программе' для приложений экосистемы Fusion."""

    def __init__(
        self,
        app_title: str,
        version_str: str,
        description: str,
        repo_slug: str,
        icon_bg_color: str = ANALYSIS_ICON_BG,
        zenodo_doi: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"О программе {app_title}")
        self.resize(540, 420)
        self.setWindowIcon(QIcon(render_app_icon_pixmap(icon_bg_color, 64)))

        clean_ver = version_str.lstrip("v")
        has_real_doi = bool(zenodo_doi and "XXXX" not in zenodo_doi)
        citation_url = (
            f"https://doi.org/{zenodo_doi}"
            if has_real_doi
            else f"https://github.com/ioyurev/{repo_slug}"
        )
        self.citation_text = (
            f"Yurev, I. O. (2026). {app_title} (Version {clean_ver}) "
            f"[Computer software]. {citation_url}"
        )
        doi_line = (
            f'<br>• DOI (Zenodo): <a href="https://doi.org/{zenodo_doi}">{zenodo_doi}</a>'
            if has_real_doi
            else ""
        )

        layout = QVBoxLayout(self)
        lbl_icon = QLabel()
        lbl_icon.setPixmap(render_app_icon_pixmap(icon_bg_color, 128))
        layout.addWidget(lbl_icon, alignment=Qt.AlignmentFlag.AlignCenter)

        tpl = (
            importlib.resources.files("fusion_common")
            .joinpath("assets/about.html")
            .read_text(encoding="utf-8")
        )
        html_text = tpl.format(
            app_title=app_title,
            version=clean_ver,
            description=description,
            repo_slug=repo_slug,
            doi_line=doi_line,
            citation_text=self.citation_text,
        )
        lbl_body = QLabel(html_text)
        lbl_body.setWordWrap(True)
        lbl_body.setOpenExternalLinks(True)
        lbl_body.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        layout.addWidget(lbl_body)

        btn_row = QHBoxLayout()
        copy_label = "Копировать ссылку для цитирования"
        self.btn_copy = QPushButton(copy_label)
        self.btn_copy.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.EditCopy,
                QStyle.StandardPixmap.SP_FileDialogDetailedView,
            )
        )
        self.btn_copy.clicked.connect(
            lambda: _copy_with_feedback(self.btn_copy, self.citation_text, copy_label)
        )
        btn_close = QPushButton("Закрыть")
        btn_close.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.WindowClose,
                QStyle.StandardPixmap.SP_DialogCloseButton,
            )
        )
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_copy)
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)


def show_fusion_about(
    app_title: str,
    version_str: str,
    description: str,
    repo_slug: str,
    icon_bg_color: str = ANALYSIS_ICON_BG,
    zenodo_doi: str = "",
    parent: QWidget | None = None,
) -> None:
    FusionAboutDialog(
        app_title=app_title,
        version_str=version_str,
        description=description,
        repo_slug=repo_slug,
        icon_bg_color=icon_bg_color,
        zenodo_doi=zenodo_doi,
        parent=parent,
    ).exec()


class FusionLogViewerDialog(QDialog):
    """Окно просмотра живого журнала работы и вывода консоли внутри GUI."""

    def __init__(
        self,
        app_title: str,
        appdata_path: Path,
        icon_bg_color: str = ANALYSIS_ICON_BG,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Журнал работы — {app_title}")
        self.resize(880, 520)
        self.setWindowIcon(QIcon(render_app_icon_pixmap(icon_bg_color, 64)))
        self.log_dir = appdata_path / "logs"

        layout = QVBoxLayout(self)
        self.text_edit = QPlainTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setFont(QFont("Consolas", 10))
        self.text_edit.setPlainText("\n".join(_LOG_STORE.lines))
        self.text_edit.moveCursor(QtGui.QTextCursor.MoveOperation.End)
        layout.addWidget(self.text_edit, 1)

        btn_row = QHBoxLayout()
        copy_label = "Копировать всё"
        self.btn_copy = QPushButton(copy_label)
        self.btn_copy.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.EditCopy,
                QStyle.StandardPixmap.SP_FileDialogDetailedView,
            )
        )
        btn_clear = QPushButton("Очистить экран")
        btn_clear.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.EditClear,
                QStyle.StandardPixmap.SP_DialogResetButton,
            )
        )
        btn_folder = QPushButton("Открыть папку логов")
        btn_folder.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.FolderOpen,
                QStyle.StandardPixmap.SP_DirOpenIcon,
            )
        )
        btn_close = QPushButton("Закрыть")
        btn_close.setIcon(
            resolve_ui_icon(
                QIcon.ThemeIcon.WindowClose,
                QStyle.StandardPixmap.SP_DialogCloseButton,
            )
        )

        self.btn_copy.clicked.connect(
            lambda: _copy_with_feedback(
                self.btn_copy, self.text_edit.toPlainText(), copy_label
            )
        )
        btn_clear.clicked.connect(self._on_clear)
        btn_folder.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.log_dir)))
        )
        btn_close.clicked.connect(self.accept)

        btn_row.addWidget(self.btn_copy)
        btn_row.addWidget(btn_clear)
        btn_row.addWidget(btn_folder)
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

        _LOG_STORE.line_added.connect(self._on_line_added)

    def _on_line_added(self, line: str) -> None:
        self.text_edit.appendPlainText(line)

    def _on_clear(self) -> None:
        _LOG_STORE.clear()
        self.text_edit.clear()


def show_fusion_logs(
    app_title: str,
    appdata_path: Path,
    icon_bg_color: str = ANALYSIS_ICON_BG,
    parent: QWidget | None = None,
) -> None:
    FusionLogViewerDialog(
        app_title=app_title,
        appdata_path=appdata_path,
        icon_bg_color=icon_bg_color,
        parent=parent,
    ).exec()
