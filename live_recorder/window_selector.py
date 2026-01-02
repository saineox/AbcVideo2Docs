"""
Window Selection Utility
Allows user to select which window to record
Uses Windows API for reliable window detection
"""

import sys


def get_available_windows():
    """
    Get list of all visible windows (Windows-specific)
    
    Returns:
        list: List of window titles
    """
    try:
        # Try pywin32 first (most reliable on Windows)
        import win32gui
        
        windows = []
        
        def enum_handler(hwnd, ctx):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title and len(title) > 0:
                    # Filter out system windows
                    if title not in ["", "Program Manager", "Default IME", "MSCTFIME UI"]:
                        windows.append(title)
        
        win32gui.EnumWindows(enum_handler, None)
        
        # Remove duplicates and sort
        return sorted(set(windows))
        
    except ImportError:
        # Fallback to PyGetWindow
        try:
            import pygetwindow as gw
            windows = gw.getAllTitles()
            windows = [w for w in windows if w and w.strip()]
            return sorted(set(windows))
        except ImportError:
            return []
    except Exception as e:
        print(f"Error getting windows: {e}")
        return []


def get_window_by_title(title):
    """
    Get window handle by title
    
    Args:
        title: Window title
    
    Returns:
        Window handle or None
    """
    try:
        import win32gui
        
        hwnd = win32gui.FindWindow(None, title)
        if hwnd:
            return hwnd
    except:
        pass
    return None


def get_window_rect(window_title):
    """
    Get window rectangle coordinates
    
    Args:
        window_title: Title of the window
    
    Returns:
        dict: {left, top, width, height} or None
    """
    try:
        import win32gui
        
        hwnd = get_window_by_title(window_title)
        if hwnd:
            rect = win32gui.GetWindowRect(hwnd)
            return {
                "left": rect[0],
                "top": rect[1],
                "width": rect[2] - rect[0],
                "height": rect[3] - rect[1]
            }
    except:
        pass
    return None


# Test
if __name__ == "__main__":
    windows = get_available_windows()
    print(f"Found {len(windows)} windows:")
    for w in windows[:15]:  # Show first 15
        print(f"  - {w}")
