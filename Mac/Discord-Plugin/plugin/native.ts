/*
 * Sulphur's Grammar Fixer - native helper (runs in Discord's main process).
 * Powers the "Update now" button: downloads the newest plugin files from GitHub, puts them into the
 * Vencord folder this Discord is patched with, and rebuilds Vencord.
 * It only ever talks to raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer.
 */

import { spawn } from "child_process";
import { app, IpcMainInvokeEvent } from "electron";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { get as httpGet } from "http";
import { get as httpsGet } from "https";
import { delimiter, join, resolve } from "path";

const BASE = process.env.SGF_UPDATE_BASE || "https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/source/discord-plugin/";
const FOLDER = "sulphursGrammarFixer";
const PLUGIN_NAME = "Sulphur's Grammar Fixer";

let busy = false;

function fetchText(url: string, redirects = 5): Promise<string | null> {
    return new Promise((resolvePromise, reject) => {
        const get = url.startsWith("https:") ? httpsGet : httpGet;
        const req = get(url, { headers: { "User-Agent": "SulphursGrammarFixer-updater" } }, res => {
            const code = res.statusCode ?? 0;
            if (code >= 300 && code < 400 && res.headers.location && redirects > 0) {
                res.resume();
                resolvePromise(fetchText(new URL(res.headers.location, url).toString(), redirects - 1));
                return;
            }
            if (code === 404) { res.resume(); resolvePromise(null); return; }
            if (code !== 200) { res.resume(); reject(new Error(`GitHub answered ${code}`)); return; }
            const chunks: Buffer[] = [];
            res.on("data", c => chunks.push(c));
            res.on("end", () => resolvePromise(Buffer.concat(chunks).toString("utf8")));
            res.on("error", reject);
        });
        req.setTimeout(20000, () => req.destroy(new Error("The download timed out")));
        req.on("error", reject);
    });
}

function isVencordFolder(dir: string): boolean {
    try {
        const pkg = join(dir, "package.json");
        return existsSync(pkg) && existsSync(join(dir, "src", "plugins"))
            && /"name"\s*:\s*"vencord"/.test(readFileSync(pkg, "utf8"));
    } catch {
        return false;
    }
}

// Vencord's patcher lives in <Vencord>/dist, so the source folder is right next to it
function findVencord(): string | null {
    const starts = [__dirname, resolve(__dirname, ".."), resolve(__dirname, "..", "..")];
    for (const d of starts) if (isVencordFolder(d)) return d;
    return null;
}

function buildEnv(): NodeJS.ProcessEnv {
    const extra: string[] = [];
    const home = process.env.HOME || process.env.USERPROFILE || "";
    if (process.platform === "win32") {
        extra.push("C:\\Program Files\\nodejs", "C:\\Program Files\\Git\\cmd");
        if (process.env.APPDATA) extra.push(join(process.env.APPDATA, "npm"));
        if (process.env.LOCALAPPDATA) extra.push(join(process.env.LOCALAPPDATA, "pnpm"));
    } else {
        extra.push("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin");
        if (home) extra.push(join(home, "Library", "pnpm"), join(home, ".local", "share", "pnpm"), join(home, ".npm-global", "bin"));
    }
    return { ...process.env, PATH: [process.env.PATH || "", ...extra].filter(Boolean).join(delimiter) };
}

function runBuild(cwd: string): Promise<{ code: number; log: string; }> {
    return new Promise(resolvePromise => {
        let log = "";
        let done = false;
        const finish = (code: number) => { if (!done) { done = true; clearTimeout(timer); resolvePromise({ code, log: log.slice(-1500) }); } };
        let child: ReturnType<typeof spawn>;
        try {
            child = spawn("pnpm", ["build"], { cwd, env: buildEnv(), shell: process.platform === "win32", windowsHide: true });
        } catch (e: any) {
            log = String(e?.message ?? e);
            resolvePromise({ code: 1, log });
            return;
        }
        const timer = setTimeout(() => { log += "\nTimed out after 6 minutes."; try { child.kill(); } catch { /* ignore */ } finish(1); }, 6 * 60 * 1000);
        child.stdout?.on("data", d => { log += d; });
        child.stderr?.on("data", d => { log += d; });
        child.on("error", e => { log += "\n" + e.message; finish(1); });
        child.on("close", code => finish(code ?? 1));
    });
}

export async function updatePlugin(_: IpcMainInvokeEvent): Promise<{ ok: boolean; error?: string; nativeChanged?: boolean; }> {
    if (busy) return { ok: false, error: "An update is already running." };
    busy = true;
    try {
        const vencord = findVencord();
        if (!vencord) {
            return { ok: false, error: "Couldn't find the Vencord folder this Discord uses. Use the update command below instead." };
        }

        let indexTsx: string | null;
        let nativeTs: string | null;
        try {
            indexTsx = await fetchText(BASE + "index.tsx");
            nativeTs = await fetchText(BASE + "native.ts");
        } catch (e: any) {
            return { ok: false, error: "Couldn't download the update: " + (e?.message ?? e) };
        }
        if (!indexTsx || !indexTsx.includes("definePlugin") || !indexTsx.includes(PLUGIN_NAME)) {
            return { ok: false, error: "The downloaded file doesn't look like the plugin, so nothing was changed." };
        }
        if (nativeTs !== null && !nativeTs.includes("updatePlugin")) {
            return { ok: false, error: "The downloaded helper doesn't look right, so nothing was changed." };
        }

        const dir = join(vencord, "src", "userplugins", FOLDER);
        const indexPath = join(dir, "index.tsx");
        const nativePath = join(dir, "native.ts");
        const oldIndex = existsSync(indexPath) ? readFileSync(indexPath, "utf8") : null;
        const oldNative = existsSync(nativePath) ? readFileSync(nativePath, "utf8") : null;

        mkdirSync(dir, { recursive: true });
        writeFileSync(indexPath, indexTsx);
        if (nativeTs !== null) writeFileSync(nativePath, nativeTs);

        const { code, log } = await runBuild(vencord);
        if (code !== 0) {
            // put the old files back so Vencord still builds
            try {
                if (oldIndex !== null) writeFileSync(indexPath, oldIndex);
                if (nativeTs !== null && oldNative !== null) writeFileSync(nativePath, oldNative);
            } catch { /* ignore */ }
            return { ok: false, error: "The build failed, so the old version was put back. " + log.split("\n").filter(Boolean).slice(-3).join(" | ") };
        }
        return { ok: true, nativeChanged: nativeTs !== null && nativeTs !== oldNative };
    } catch (e: any) {
        return { ok: false, error: String(e?.message ?? e) };
    } finally {
        busy = false;
    }
}

export async function restart(_: IpcMainInvokeEvent) {
    app.relaunch();
    app.exit();
}
