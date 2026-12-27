import ctypes

from app.ui.main_windows import ImgStudioWindow


def _set_app_user_model_id(app_id: str) -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


def main() -> None:
    _set_app_user_model_id("Irwandi.IMG_Studio.App")
    app = ImgStudioWindow()
    app.mainloop()


if __name__ == "__main__":
    main()