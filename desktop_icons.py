"""Read and move real desktop icons via the shell's IFolderView interface.

This is the documented way Explorer exposes desktop icon positions:
ShellWindows -> desktop browser -> active shell view -> IFolderView.
"""
import ctypes
import json
from ctypes import POINTER, byref, c_int, c_uint, c_void_p, wintypes

import comtypes
import comtypes.client
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
import win32com.client
import win32gui
from win32com.shell import shell, shellcon

SWC_DESKTOP = 8
SWFO_NEEDDISPATCH = 1
SVSI_POSITIONITEM = 0x80
SVGIO_ALLVIEW = 2

SID_STopLevelBrowser = GUID("{4C96BE40-915C-11CF-99D3-00AA004AE837}")


def _slot(name):
    """Vtable placeholder for methods we never call."""
    return COMMETHOD([], HRESULT, name)


class IServiceProvider(IUnknown):
    _iid_ = GUID("{6D5140C1-7436-11CE-8034-00AA006009FA}")
    _methods_ = [
        COMMETHOD([], HRESULT, "QueryService",
                  (["in"], POINTER(GUID), "guidService"),
                  (["in"], POINTER(GUID), "riid"),
                  (["out"], POINTER(POINTER(IUnknown)), "ppv")),
    ]


class IShellBrowser(IUnknown):
    _iid_ = GUID("{000214E2-0000-0000-C000-000000000046}")
    _methods_ = [_slot(n) for n in (
        "GetWindow", "ContextSensitiveHelp", "InsertMenusSB", "SetMenuSB",
        "RemoveMenusSB", "SetStatusTextSB", "EnableModelessSB",
        "TranslateAcceleratorSB", "BrowseObject", "GetViewStateStream",
        "GetControlWindow", "SendControlMsg")] + [
        COMMETHOD([], HRESULT, "QueryActiveShellView",
                  (["out"], POINTER(POINTER(IUnknown)), "ppshv")),
    ]


class IFolderView(IUnknown):
    _iid_ = GUID("{CDE725B0-CCC9-4519-917E-325D72FAB4CE}")
    _methods_ = [_slot(n) for n in (
        "GetCurrentViewMode", "SetCurrentViewMode", "GetFolder")] + [
        COMMETHOD([], HRESULT, "Item",
                  (["in"], c_int, "iItemIndex"),
                  (["out"], POINTER(c_void_p), "ppidl")),
        COMMETHOD([], HRESULT, "ItemCount",
                  (["in"], c_uint, "uFlags"),
                  (["out"], POINTER(c_int), "pcItems")),
    ] + [_slot(n) for n in ("Items", "GetSelectionMarkedItem", "GetFocusedItem")] + [
        COMMETHOD([], HRESULT, "GetItemPosition",
                  (["in"], c_void_p, "pidl"),
                  (["out"], POINTER(wintypes.POINT), "ppt")),
        COMMETHOD([], HRESULT, "GetSpacing",
                  (["in"], POINTER(wintypes.POINT), "ppt")),
        _slot("GetDefaultSpacing"),
        _slot("GetAutoArrange"),
        _slot("SelectItem"),
        COMMETHOD([], HRESULT, "SelectAndPositionItems",
                  (["in"], c_uint, "cidl"),
                  (["in"], POINTER(c_void_p), "apidl"),
                  (["in"], POINTER(wintypes.POINT), "apt"),
                  (["in"], wintypes.DWORD, "dwFlags")),
    ]


class DesktopIcons:
    def __init__(self):
        comtypes.CoInitialize()
        shdocvw = comtypes.client.GetModule("shdocvw.dll")
        windows = comtypes.client.CreateObject(shdocvw.ShellWindows, interface=shdocvw.IShellWindows)
        empty = comtypes.automation.VARIANT()
        result = windows.FindWindowSW(empty, empty, SWC_DESKTOP, SWFO_NEEDDISPATCH)
        disp = result[1] if isinstance(result, tuple) else result
        browser = disp.QueryInterface(IServiceProvider).QueryService(
            byref(SID_STopLevelBrowser), byref(IShellBrowser._iid_)).QueryInterface(IShellBrowser)
        self.view = browser.QueryActiveShellView().QueryInterface(IFolderView)
        self._pidls = []

    def icons(self):
        """List of (pidl, (x, y)) for every desktop icon."""
        out = []
        for i in range(self.view.ItemCount(SVGIO_ALLVIEW)):
            pidl = self.view.Item(i)
            self._pidls.append(pidl)
            pt = self.view.GetItemPosition(pidl)
            out.append((pidl, (pt.x, pt.y)))
        return out

    def position(self, pidl):
        pt = self.view.GetItemPosition(pidl)
        return pt.x, pt.y

    def origin(self):
        """Screen coordinates of the icon view's (0, 0)."""
        found = []

        def check(hwnd, _):
            defview = win32gui.FindWindowEx(hwnd, 0, "SHELLDLL_DefView", None)
            if defview:
                found.append(win32gui.FindWindowEx(defview, 0, "SysListView32", None))

        win32gui.EnumWindows(check, None)
        return win32gui.ClientToScreen(found[0], (0, 0)) if found else (0, 0)

    def spacing(self):
        pt = wintypes.POINT()
        self.view.GetSpacing(byref(pt))
        return pt.x, pt.y

    def move(self, pidl, x, y):
        self.move_many([(pidl, (x, y))])

    def move_many(self, moves):
        """Move several icons in one call: moves is a list of (pidl, (x, y))."""
        n = len(moves)
        arr = (c_void_p * n)(*[pidl for pidl, _ in moves])
        pts = (wintypes.POINT * n)(*[wintypes.POINT(int(x), int(y)) for _, (x, y) in moves])
        self.view.SelectAndPositionItems(n, arr, pts, SVSI_POSITIONITEM)

    @staticmethod
    def name(pidl):
        """Stable name for an icon (file name, or a shell GUID for things like the Recycle Bin)."""
        folder = shell.SHGetDesktopFolder()
        flags = shellcon.SHGDN_INFOLDER | shellcon.SHGDN_FORPARSING
        return folder.GetDisplayNameOf(shell.AddressAsPIDL(pidl), flags)

    def save_layout(self, path):
        layout = {self.name(pidl): pos for pidl, pos in self.icons()}
        with open(path, "w") as f:
            json.dump(layout, f, indent=1)

    def restore_layout(self, path):
        with open(path) as f:
            return self.apply_layout(json.load(f))

    def apply_layout(self, layout):
        """Move icons to positions from a {name: (x, y)} layout. Returns how many moved."""
        moves = [(pidl, layout[self.name(pidl)]) for pidl, _ in self.icons() if self.name(pidl) in layout]
        if moves:
            self.move_many(moves)
        return len(moves)

    @staticmethod
    def show_desktop():
        win32com.client.Dispatch("Shell.Application").MinimizeAll()

    @staticmethod
    def restore_windows():
        win32com.client.Dispatch("Shell.Application").UndoMinimizeALL()

    def close(self):
        for p in self._pidls:
            ctypes.windll.ole32.CoTaskMemFree(c_void_p(p))
        self._pidls.clear()


if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    d = DesktopIcons()
    print("spacing", d.spacing(), "origin", d.origin())
    for pidl, pos in d.icons():
        print(pos)
    d.close()
