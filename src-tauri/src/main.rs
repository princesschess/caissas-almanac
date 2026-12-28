#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};

struct PythonServer {
    child: Mutex<Option<Child>>,
}

fn pick_free_port() -> Result<u16, String> {
    let listener = TcpListener::bind("127.0.0.1:0")
        .map_err(|error| format!("Could not bind a local Caïssa’s Almanac port: {error}"))?;
    listener
        .local_addr()
        .map(|addr| addr.port())
        .map_err(|error| format!("Could not read the local Caïssa’s Almanac port: {error}"))
}

fn bundled_python_candidates(root: &Path, resource: Option<&Path>, exe_dir: Option<&Path>) -> Vec<PathBuf> {
    let mut candidates = Vec::new();
    if let Some(resource) = resource {
        candidates.push(resource.join("python").join("bin").join("python3"));
        candidates.push(resource.join("python3"));
        candidates.push(resource.join("chessopedia-python"));
        candidates.push(resource.join("sidecar").join("python3"));
    }
    candidates.push(root.join("python").join("bin").join("python3"));
    candidates.push(root.join("chessopedia-python"));
    if let Some(exe_dir) = exe_dir {
        candidates.push(exe_dir.join("python3"));
        candidates.push(exe_dir.join("chessopedia-python"));
        candidates.push(exe_dir.join("python").join("bin").join("python3"));
    }
    candidates
}

fn resolve_python(app: &tauri::AppHandle, root: &Path) -> String {
    if let Ok(explicit) = std::env::var("CHESSOPEDIA_PYTHON") {
        if !explicit.trim().is_empty() {
            return explicit;
        }
    }
    let resource = app.path().resource_dir().ok();
    let exe_dir = std::env::current_exe()
        .ok()
        .and_then(|path| path.parent().map(Path::to_path_buf));
    for candidate in bundled_python_candidates(root, resource.as_deref(), exe_dir.as_deref()) {
        if candidate.is_file() {
            return candidate.to_string_lossy().into_owned();
        }
    }
    "python3".to_string()
}

fn project_root(app: &tauri::AppHandle) -> PathBuf {
    if let Ok(root) = std::env::var("CHESSOPEDIA_ROOT") {
        return PathBuf::from(root);
    }
    let repo = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .map(Path::to_path_buf)
        .unwrap_or_else(|| PathBuf::from("."));
    if repo.join("chessopedia").is_dir() && repo.join("static").is_dir() {
        return repo;
    }
    if let Ok(resource) = app.path().resource_dir() {
        if let Some(root) = packaged_resource_root(&resource) {
            return root;
        }
    }
    repo
}

fn packaged_resource_root(resource: &Path) -> Option<PathBuf> {
    let nested = resource.join("resources");
    if nested.join("chessopedia").is_dir() {
        return Some(nested);
    }
    if resource.join("chessopedia").is_dir() {
        return Some(resource.to_path_buf());
    }
    None
}

fn writable_data_dir(app: &tauri::AppHandle) -> Result<PathBuf, String> {
    let data_dir = app
        .path()
        .app_data_dir()
        .map_err(|error| format!("Could not resolve the Caïssa’s Almanac app-data directory: {error}"))?;
    std::fs::create_dir_all(&data_dir).map_err(|error| {
        format!(
            "Could not create the writable Caïssa’s Almanac data directory {}: {error}",
            data_dir.display()
        )
    })?;
    Ok(data_dir)
}

fn spawn_server(app: &tauri::AppHandle, root: &Path, port: u16) -> Result<Child, String> {
    let python = resolve_python(app, root);
    let data_dir = writable_data_dir(app)?;
    let packaged = root.join("chessopedia").is_dir()
        && !root.join("scripts").is_dir()
        && std::env::var("CHESSOPEDIA_ROOT").is_err();
    Command::new(&python)
        .current_dir(root)
        .env("PYTHONPATH", root)
        .env("PYTHONDONTWRITEBYTECODE", "1")
        .env("CHESSOPEDIA_DATA_DIR", &data_dir)
        .env(
            "CHESSOPEDIA_PACKAGED",
            if packaged { "1" } else { "0" },
        )
        .args([
            "-m",
            "chessopedia",
            "--host",
            "127.0.0.1",
            "--port",
            &port.to_string(),
            "--no-browser",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::inherit())
        .stderr(Stdio::inherit())
        .spawn()
        .map_err(|error| {
            format!(
                "Caïssa’s Almanac could not start its local Python server ({python}): {error}. Install Python 3 or use a build that includes a bundled interpreter, then reopen Caïssa’s Almanac."
            )
        })
}

fn wait_for_health(port: u16, timeout: Duration) -> Result<(), String> {
    let start = Instant::now();
    while start.elapsed() < timeout {
        if let Ok(mut stream) = TcpStream::connect(("127.0.0.1", port)) {
            let request = format!(
                "GET /api/health HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n"
            );
            if stream.write_all(request.as_bytes()).is_ok() {
                let mut body = String::new();
                let _ = stream.read_to_string(&mut body);
                if body.contains("200") && body.contains("\"ok\": true") {
                    return Ok(());
                }
            }
        }
        thread::sleep(Duration::from_millis(120));
    }
    Err(format!(
        "Caïssa’s Almanac health check timed out on 127.0.0.1:{port}"
    ))
}

fn stop_server(state: &PythonServer) {
    if let Ok(mut guard) = state.child.lock() {
        if let Some(mut child) = guard.take() {
            let _ = child.kill();
            let _ = child.wait();
        }
    }
}

fn html_escape(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}

fn show_startup_error(app: &tauri::AppHandle, message: &str) {
    eprintln!("Caïssa’s Almanac failed to start: {message}");
    let body = format!(
        "<main style=\"font-family:Georgia,serif;padding:2rem;max-width:40rem;line-height:1.45\"><h1>Caïssa’s Almanac could not start</h1><p>{}</p><p>The local encyclopedia server did not launch. Caïssa’s Almanac stays offline and does not open a remote page.</p></main>",
        html_escape(message)
    );
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.set_title("Caïssa’s Almanac — could not start");
        let script = format!(
            "document.documentElement.innerHTML = {};",
            serde_json::to_string(&format!(
                "<head><meta charset=\"utf-8\"><title>Caïssa’s Almanac could not start</title></head><body>{body}</body>"
            ))
            .unwrap_or_else(|_| "\"<p>Caïssa’s Almanac could not start.</p>\"".to_string())
        );
        let _ = window.eval(&script);
        return;
    }
    let _ = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("launch-error.html".into()))
        .title("Caïssa’s Almanac — could not start")
        .inner_size(720.0, 420.0)
        .build();
}

fn main() {
    match tauri::Builder::default()
        .setup(|app| {
            let handle = app.handle().clone();
            let start = (|| -> Result<(), String> {
                let port = pick_free_port()?;
                let root = project_root(&handle);
                let child = spawn_server(&handle, &root, port)?;
                app.manage(PythonServer {
                    child: Mutex::new(Some(child)),
                });
                wait_for_health(port, Duration::from_secs(20))?;
                let url = format!("http://127.0.0.1:{port}/");
                let parsed = url
                    .parse()
                    .map_err(|error| format!("Could not open the local Caïssa’s Almanac URL: {error}"))?;
                if let Some(window) = app.get_webview_window("main") {
                    window
                        .navigate(parsed)
                        .map_err(|error| format!("Could not open the Caïssa’s Almanac window: {error}"))?;
                } else {
                    WebviewWindowBuilder::new(app, "main", WebviewUrl::External(parsed))
                        .title("Caïssa’s Almanac — The Multimedia Encyclopedia of Chess (TEST 0.7.2-wave12)")
                        .inner_size(1440.0, 900.0)
                        .min_inner_size(1024.0, 700.0)
                        .build()
                        .map_err(|error| format!("Could not create the Caïssa’s Almanac window: {error}"))?;
                }
                Ok(())
            })();
            if let Err(error) = start {
                if let Some(state) = app.try_state::<PythonServer>() {
                    stop_server(&state);
                }
                show_startup_error(&handle, &error);
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if matches!(
                event,
                tauri::WindowEvent::CloseRequested { .. } | tauri::WindowEvent::Destroyed
            ) {
                if let Some(state) = window.app_handle().try_state::<PythonServer>() {
                    stop_server(&state);
                }
            }
        })
        .build(tauri::generate_context!())
    {
        Ok(app) => {
            app.run(|app, event| {
                if matches!(event, RunEvent::Exit | RunEvent::ExitRequested { .. }) {
                    if let Some(state) = app.try_state::<PythonServer>() {
                        stop_server(&state);
                    }
                }
            });
        }
        Err(error) => {
            eprintln!("Caïssa’s Almanac desktop shell could not start: {error}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{bundled_python_candidates, packaged_resource_root, pick_free_port};
    use std::net::TcpListener;
    use std::path::{Path, PathBuf};

    #[test]
    fn ephemeral_port_binds_localhost() {
        let port = pick_free_port().expect("pick ephemeral port");
        assert!(port > 0);
        let listener = TcpListener::bind(("127.0.0.1", port)).expect("reuse picked port");
        assert_eq!(listener.local_addr().unwrap().ip().to_string(), "127.0.0.1");
    }

    #[test]
    fn bundled_python_is_preferred_over_system_fallback() {
        let root = Path::new("/tmp/chessopedia-root");
        let resource = Path::new("/tmp/chessopedia-resources");
        let exe_dir = Path::new("/tmp/chessopedia-macos");
        let candidates = bundled_python_candidates(root, Some(resource), Some(exe_dir));
        assert_eq!(
            candidates[0],
            PathBuf::from("/tmp/chessopedia-resources/python/bin/python3")
        );
        assert!(candidates.iter().any(|path| path.ends_with("chessopedia-python")));
        assert!(!candidates.iter().any(|path| path == Path::new("python3")));
    }

    #[test]
    fn packaged_resources_live_under_non_colliding_subdirectory() {
        let nested = Path::new("/tmp/chessopedia-resources-root");
        let _ = std::fs::create_dir_all(nested.join("resources").join("chessopedia"));
        assert_eq!(
            packaged_resource_root(nested),
            Some(nested.join("resources"))
        );
        let _ = std::fs::remove_dir_all(nested);
    }
}
