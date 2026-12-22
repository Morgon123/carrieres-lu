//! Window-local input tracking and Windows session notifications. The subclass
//! only sets flags: never re-enter Slint or borrow State inside a native callback.
use super::security::Security;
use anyhow::{ensure, Result};
use std::sync::atomic::AtomicU32;
use std::sync::atomic::{AtomicBool, Ordering};
use windows_sys::Win32::{
    Foundation::{GlobalFree, HWND, LPARAM, LRESULT, WPARAM},
    Graphics::Gdi::*,
    Storage::Xps::{AbortDoc, EndDoc, EndPage, StartDocW, StartPage, DOCINFOW},
    System::LibraryLoader::GetModuleHandleW,
    System::RemoteDesktop::{
        WTSRegisterSessionNotification, WTSUnRegisterSessionNotification, NOTIFY_FOR_THIS_SESSION,
    },
    UI::{
        Controls::Dialogs::*,
        Input::KeyboardAndMouse::{GetActiveWindow, GetLastInputInfo, LASTINPUTINFO},
        Shell::{DefSubclassProc, RemoveWindowSubclass, SetWindowSubclass},
        WindowsAndMessaging::*,
    },
};

static LOCK: AtomicBool = AtomicBool::new(false);
static LAST_INPUT: AtomicU32 = AtomicU32::new(0);
pub fn pending() -> bool {
    LOCK.load(Ordering::Acquire)
}
pub fn poll(security: &mut Security) -> bool {
    // Update the input timestamp even in the background. Typing in a different
    // application must not keep an unattended vault open.
    let mut input = LASTINPUTINFO {
        cbSize: std::mem::size_of::<LASTINPUTINFO>() as u32,
        dwTime: 0,
    };
    // SAFETY: the OS writes to a caller-owned LASTINPUTINFO. Neither HWND is dereferenced.
    unsafe {
        if GetLastInputInfo(&mut input) != 0
            && LAST_INPUT.swap(input.dwTime, Ordering::Relaxed) != input.dwTime
        {
            let win = GetActiveWindow();
            if !win.is_null() && GetForegroundWindow() == win {
                security.foreground_input();
            }
        }
    }
    LOCK.swap(false, Ordering::AcqRel)
}

// Slint can defer creating its native window until the first frame and may
// recreate it when switching renderers. Own a separate invisible top-level
// window on the same thread for WTS and power broadcasts.
pub struct Listener(HWND);
impl Listener {
    pub fn install() -> Result<Self> {
        // SAFETY: STATIC is a system class. The listener lives on the thread
        // running the message loop and carries no pointers to Rust data.
        unsafe {
            let win = CreateWindowExW(
                0,
                windows_sys::w!("STATIC"),
                std::ptr::null(),
                WS_POPUP,
                0,
                0,
                0,
                0,
                std::ptr::null_mut(),
                std::ptr::null_mut(),
                GetModuleHandleW(std::ptr::null()),
                std::ptr::null(),
            );
            ensure!(
                !win.is_null(),
                "Fenêtre de notification Windows indisponible. {}",
                std::io::Error::last_os_error()
            );
            let listener = Self(win);
            ensure!(
                SetWindowSubclass(win, Some(events), 1, 0) != 0,
                "Suivi de session indisponible. {}",
                std::io::Error::last_os_error()
            );
            ensure!(
                WTSRegisterSessionNotification(win, NOTIFY_FOR_THIS_SESSION) != 0,
                "Notifications de verrouillage Windows indisponibles. {}",
                std::io::Error::last_os_error()
            );
            Ok(listener)
        }
    }
    pub fn simulate_lock(&self) {
        // SAFETY: post a synchronous notification to our own live HWND.
        unsafe {
            SendMessageW(self.0, WM_WTSSESSION_CHANGE, WTS_SESSION_LOCK as usize, 0);
        }
    }
}
impl Drop for Listener {
    fn drop(&mut self) {
        // SAFETY: destroy the owned HWND on its creating thread. Its
        // WM_NCDESTROY handler also unregisters WTS notifications.
        unsafe {
            DestroyWindow(self.0);
        }
    }
}
unsafe extern "system" fn events(
    win: HWND,
    msg: u32,
    w: WPARAM,
    l: LPARAM,
    id: usize,
    _: usize,
) -> LRESULT {
    match msg {
        WM_WTSSESSION_CHANGE
            if matches!(
                w as u32,
                WTS_SESSION_LOCK | WTS_REMOTE_DISCONNECT | WTS_CONSOLE_DISCONNECT
            ) =>
        {
            LOCK.store(true, Ordering::Release)
        }
        WM_POWERBROADCAST if w as u32 == PBT_APMSUSPEND => LOCK.store(true, Ordering::Release),
        WM_NCDESTROY => {
            WTSUnRegisterSessionNotification(win);
            RemoveWindowSubclass(win, Some(events), id);
        }
        _ => {}
    }
    DefSubclassProc(win, msg, w, l)
}

// Send the key directly to the chosen printer. No temporary text/PDF file,
// shell invocation, command-line argument or sensitive print-job title.
pub fn print_key(
    cancelled: &AtomicBool,
    request: impl FnOnce() -> Option<zeroize::Zeroizing<String>>,
) -> Result<()> {
    let active = || !pending() && !cancelled.load(Ordering::Acquire);
    let mut dlg = PRINTDLGW {
        lStructSize: std::mem::size_of::<PRINTDLGW>() as u32,
        // This worker owns the dialog and all GDI objects on this thread.
        Flags: PD_RETURNDC
            | PD_USEDEVMODECOPIESANDCOLLATE
            | PD_NOPAGENUMS
            | PD_NOSELECTION
            | PD_HIDEPRINTTOFILE,
        ..Default::default()
    };
    // SAFETY: all input strings live through the synchronous GDI calls. The
    // dialog returns caller-owned global handles and a DC, released below.
    unsafe {
        let accepted = PrintDlgW(&mut dlg) != 0;
        if !dlg.hDevMode.is_null() {
            GlobalFree(dlg.hDevMode);
        }
        if !dlg.hDevNames.is_null() {
            GlobalFree(dlg.hDevNames);
        }
        let dc = dlg.hDC;
        if !accepted {
            if !dc.is_null() {
                DeleteDC(dc);
            }
            ensure!(CommDlgExtendedError() == 0, "Impression indisponible.");
            return Ok(());
        }
        ensure!(!dc.is_null(), "Imprimante indisponible.");
        let title: Vec<u16> = "Carrières LU\0".encode_utf16().collect();
        let doc = DOCINFOW {
            cbSize: std::mem::size_of::<DOCINFOW>() as i32,
            lpszDocName: title.as_ptr(),
            ..Default::default()
        };
        let dpi = GetDeviceCaps(dc, LOGPIXELSY as i32);
        let font = CreateFontW(
            -dpi / 6,
            0,
            0,
            0,
            400,
            0,
            0,
            0,
            DEFAULT_CHARSET as u32,
            0,
            0,
            0,
            0,
            std::ptr::null(),
        );
        let prior = if font.is_null() {
            std::ptr::null_mut()
        } else {
            SelectObject(dc, font)
        };
        // A virtual printer may display a second dialog during StartDocW.
        // Ask the UI for the key only after the printer is ready.
        let started = active() && StartDocW(dc, &doc) > 0;
        let ready = started && active() && StartPage(dc) > 0 && active();
        let code = if ready { request() } else { None };
        let ok = code.as_ref().is_some_and(|code| {
            active()
                && [
                    "Carrières LU — Clé de récupération",
                    code.as_str(),
                    "Conservez cette clé en lieu sûr, séparément des sauvegardes.",
                ]
                .iter()
                .enumerate()
                .all(|(i, line)| {
                    let wide = zeroize::Zeroizing::new(line.encode_utf16().collect::<Vec<_>>());
                    TextOutW(
                        dc,
                        dpi / 2,
                        dpi / 2 + i as i32 * dpi / 2,
                        wide.as_ptr(),
                        wide.len() as i32,
                    ) != 0
                })
                && active()
                && EndPage(dc) > 0
                && active()
                && EndDoc(dc) > 0
        });
        if started && !ok {
            AbortDoc(dc);
        }
        if !prior.is_null() {
            SelectObject(dc, prior);
        }
        if !font.is_null() {
            DeleteObject(font);
        }
        DeleteDC(dc);
        ensure!(ok, "Impression interrompue.");
    }
    Ok(())
}
