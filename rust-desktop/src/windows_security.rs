//! Window-local input tracking and Windows session notifications. The subclass
//! only sets flags: never re-enter Slint or borrow State inside a native callback.
use super::{security::Security, App};
use anyhow::{ensure, Result};
use raw_window_handle::{HasWindowHandle, RawWindowHandle};
use slint::ComponentHandle;
use std::sync::atomic::{AtomicBool, Ordering};
use windows_sys::Win32::{
    Foundation::{GlobalFree, HWND, LPARAM, LRESULT, WPARAM},
    Graphics::Gdi::*,
    Storage::Xps::{AbortDoc, EndDoc, EndPage, StartDocW, StartPage, DOCINFOW},
    System::RemoteDesktop::{
        WTSRegisterSessionNotification, WTSUnRegisterSessionNotification, NOTIFY_FOR_THIS_SESSION,
    },
    UI::{
        Controls::Dialogs::*,
        Shell::{DefSubclassProc, RemoveWindowSubclass, SetWindowSubclass},
        WindowsAndMessaging::*,
    },
};

static LOCK: AtomicBool = AtomicBool::new(false);
static ACTIVITY: AtomicBool = AtomicBool::new(false);
pub fn pending() -> bool {
    LOCK.load(Ordering::Acquire)
}
pub fn poll(security: &mut Security) -> bool {
    if ACTIVITY.swap(false, Ordering::AcqRel) {
        security.activity();
    }
    LOCK.swap(false, Ordering::AcqRel)
}

fn hwnd(ui: &App) -> Result<HWND> {
    let handle = ui.window().window_handle();
    match handle
        .window_handle()
        .map_err(|_| anyhow::anyhow!("Fenêtre Windows indisponible."))?
        .as_raw()
    {
        RawWindowHandle::Win32(w) => Ok(w.hwnd.get() as HWND),
        _ => anyhow::bail!("Fenêtre Windows indisponible."),
    }
}
// Exercise our actual registered window procedure without locking Windows.
pub fn simulate_lock(ui: &App) -> Result<()> {
    let win = hwnd(ui)?;
    // SAFETY: this sends a notification with no pointer payload to our own HWND.
    unsafe {
        SendMessageW(win, WM_WTSSESSION_CHANGE, WTS_SESSION_LOCK as usize, 0);
    }
    Ok(())
}
pub fn install(ui: &App) -> Result<()> {
    let win = hwnd(ui)?;
    // SAFETY: the live top-level HWND belongs to this GUI thread. No pointer
    // to Rust state crosses the FFI boundary. WM_NCDESTROY unregisters us.
    unsafe {
        ensure!(
            SetWindowSubclass(win, Some(events), 1, 0) != 0,
            "Suivi d’activité indisponible."
        );
        ensure!(
            WTSRegisterSessionNotification(win, NOTIFY_FOR_THIS_SESSION) != 0,
            "Notifications de verrouillage Windows indisponibles."
        );
    }
    Ok(())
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
        WM_KEYDOWN | WM_SYSKEYDOWN | WM_LBUTTONDOWN | WM_RBUTTONDOWN | WM_MOUSEWHEEL
        | WM_MOUSEHWHEEL | WM_POINTERDOWN | WM_TOUCH => ACTIVITY.store(true, Ordering::Release),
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
pub fn print_key(ui: &App, code: &str) -> Result<()> {
    let mut dlg = PRINTDLGW {
        lStructSize: std::mem::size_of::<PRINTDLGW>() as u32,
        hwndOwner: hwnd(ui)?,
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
        let started = !pending() && StartDocW(dc, &doc) > 0;
        let ok = started
            && StartPage(dc) > 0
            && [
                "Carrières LU — Clé de récupération",
                code,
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
            && EndPage(dc) > 0
            && EndDoc(dc) > 0;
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
