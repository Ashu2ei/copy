# import os
# import sys

# if getattr(sys, 'frozen', False):
#     # PyInstaller EXE
#     base_path = os.path.dirname(sys.executable)
#     playwright_path = os.path.join(base_path, "_internal", "ms-playwright")
# else:
#     # Normal Python run
#     playwright_path = os.path.join(os.path.dirname(__file__), "ms-playwright")

# os.environ["PLAYWRIGHT_BROWSERS_PATH"] = playwright_path

# import ttkbootstrap as tb
# from gui.fms_app import FMSApp

# if __name__ == "__main__":
#     # Create the main window
#     root = tb.Window(themename="flatly")
    
#     # Create the application
#     app = FMSApp(root)
    
#     # Start the main loop
#     root.mainloop()

