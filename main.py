"""نقطه شروع اجرای بازی هزارتو."""
import sys
from app import App

def main():
    # --en remains available as an optional one-time English override.
    language_override = "en" if "--en" in sys.argv else None
    App(language_override=language_override).run()

if __name__ == "__main__":
    main()
