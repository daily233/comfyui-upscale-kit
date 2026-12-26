"""Download SeedVR2 3B INT8 + VAE and VOSR 2.0 (1.4B) weights into ComfyUI/models.

Uses direct multi-connection HTTP Range downloads (bypassing hf_xet stalls) with
automatic retries and optional ModelScope / hf-mirror.com acceleration.
"""
import argparse
import concurrent.futures
import os
import threading
import time
import urllib.request
from pathlib import Path

USER_AGENT = "comfyui-upscale-kit/1.0"


def _probe_url(url: str) -> tuple[str, int, bool]:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        final_url = resp.geturl()
        length = int(resp.headers.get("Content-Length") or 0)
        accepts_ranges = "bytes" in (resp.headers.get("Accept-Ranges") or "").lower()
    if not accepts_ranges and length > 0:
        # Test small range request in case CDN omits Accept-Ranges on HEAD
        req2 = urllib.request.Request(
            final_url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-1"}
        )
        try:
            with urllib.request.urlopen(req2, timeout=20) as r2:
                accepts_ranges = r2.status == 206
        except Exception:
            accepts_ranges = False
    return final_url, length, accepts_ranges


def download_url(url: str, dest: Path, workers: int = 8) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    print(f"Downloading {url}\n  -> {dest}", flush=True)

    final_url, total, supports_range = _probe_url(url)

    # Small files or non-range servers: simple single stream
    if not supports_range or total < 16 * 1024 * 1024:
        req = urllib.request.Request(final_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
            while True:
                buf = resp.read(1024 * 1024)
                if not buf:
                    break
                f.write(buf)
        tmp.replace(dest)
        print(f"Downloaded: {dest.name} ({dest.stat().st_size / 1e9:.2f} GB)", flush=True)
        return

    # Pre-allocate file for parallel range writes
    with open(tmp, "wb") as f:
        f.truncate(total)

    chunk_size = 16 * 1024 * 1024  # 16 MB per chunk
    ranges = [(start, min(start + chunk_size - 1, total - 1)) for start in range(0, total, chunk_size)]
    lock = threading.Lock()
    done_bytes = [0]
    last_report = [time.monotonic()]
    t0 = time.monotonic()

    def fetch_chunk(start: int, end: int) -> None:
        expected = end - start + 1
        for attempt in range(1, 6):
            try:
                req = urllib.request.Request(
                    final_url,
                    headers={"User-Agent": USER_AGENT, "Range": f"bytes={start}-{end}"},
                )
                buf = bytearray()
                with urllib.request.urlopen(req, timeout=60) as resp:
                    while True:
                        part = resp.read(512 * 1024)
                        if not part:
                            break
                        buf.extend(part)
                if len(buf) != expected:
                    raise IOError(f"Short read {len(buf)} != {expected}")
                with lock:
                    with open(tmp, "r+b") as f:
                        f.seek(start)
                        f.write(buf)
                    done_bytes[0] += expected
                    now = time.monotonic()
                    if now - last_report[0] >= 3.0 or done_bytes[0] == total:
                        last_report[0] = now
                        pct = done_bytes[0] * 100.0 / total
                        speed = done_bytes[0] / max(now - t0, 0.01) / (1024 * 1024)
                        print(
                            f"  {dest.name}: {pct:5.1f}% ({done_bytes[0] / 1e9:.2f}/{total / 1e9:.2f} GB) @ {speed:.1f} MB/s",
                            flush=True,
                        )
                return
            except Exception as exc:
                if attempt == 5:
                    raise RuntimeError(f"Failed chunk {start}-{end}: {exc}") from exc
                time.sleep(attempt * 1.5)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(fetch_chunk, s, e) for s, e in ranges]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    tmp.replace(dest)
    elapsed = time.monotonic() - t0
    print(
        f"Downloaded: {dest.name} ({dest.stat().st_size / 1e9:.2f} GB in {elapsed:.1f}s)",
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Download SeedVR2 3B INT8 and VOSR2 1.4B models.")
    parser.add_argument(
        "--models-dir",
        default=str(Path(__file__).resolve().parent.parent / "ComfyUI" / "models"),
        help="Target ComfyUI/models directory",
    )
    parser.add_argument(
        "--mirror",
        action="store_true",
        help="Use ModelScope (SeedVR2) and hf-mirror.com (VOSR2) for faster downloads in China",
    )
    parser.add_argument(
        "--only",
        choices=["all", "seedvr2", "vosr2"],
        default="all",
        help="Download only a subset of models",
    )
    parser.add_argument("--workers", type=int, default=8, help="Parallel HTTP connections")
    args = parser.parse_args()

    hf_base = "https://hf-mirror.com" if args.mirror else "https://huggingface.co"
    models_dir = Path(args.models_dir).resolve()
    models_dir.mkdir(parents=True, exist_ok=True)

    if args.only in ("all", "seedvr2"):
        print("=== [1/2] Downloading SeedVR2 3B INT8 & VAE ===", flush=True)
        for repo_file in [
            "diffusion_models/seedvr2_3b_int8_convrot.safetensors",
            "vae/seedvr2_ema_vae_fp16.safetensors",
        ]:
            target = models_dir / repo_file
            if target.is_file():
                print(f"Already exists: {target}", flush=True)
                continue
            urls = [f"{hf_base}/Comfy-Org/SeedVR2/resolve/main/{repo_file}"]
            if args.mirror:
                urls.insert(0, f"https://modelscope.cn/models/Comfy-Org/SeedVR2/resolve/master/{repo_file}")
            last_err = None
            for u in urls:
                try:
                    download_url(u, target, workers=args.workers)
                    last_err = None
                    break
                except Exception as exc:
                    last_err = exc
                    print(f"Fallback from {u} ({exc})", flush=True)
            if last_err:
                raise last_err

    if args.only in ("all", "vosr2"):
        print("=== [2/2] Downloading VOSR 2.0 1.4B bundle (CSWRY/VOSR) ===", flush=True)
        vosr_root = models_dir / "vosr2"
        bundle_dir = vosr_root / "VOSR2"
        vae_dir = bundle_dir / "Qwen-Image-vae-2d"
        vae_dir.mkdir(parents=True, exist_ok=True)

        files_to_fetch = [
            ("VOSR2/args.json", bundle_dir / "args.json"),
            ("VOSR2/checkpoints/ema_model.safetensors", bundle_dir / "checkpoints" / "ema_model.safetensors"),
            ("Qwen-Image-vae-2d/config.json", vae_dir / "config.json"),
            ("Qwen-Image-vae-2d/diffusion_pytorch_model.safetensors", vae_dir / "diffusion_pytorch_model.safetensors"),
        ]
        for repo_file, target in files_to_fetch:
            if target.is_file():
                print(f"Already exists: {target}", flush=True)
                continue
            download_url(f"{hf_base}/CSWRY/VOSR/resolve/main/{repo_file}", target, workers=args.workers)

        dinov2_dest = bundle_dir / "dinov2_vitl14.safetensors"
        if dinov2_dest.is_file():
            print(f"Already exists: {dinov2_dest}", flush=True)
        else:
            pth_tmp = bundle_dir / "dinov2_vitl14_pretrain.pth"
            download_url(
                f"{hf_base}/CSWRY/VOSR/resolve/main/torch_cache/checkpoints/dinov2_vitl14_pretrain.pth",
                pth_tmp,
                workers=args.workers,
            )
            import torch
            from safetensors.torch import save_file

            print(f"Converting {pth_tmp.name} -> {dinov2_dest.name} ...", flush=True)
            sd = torch.load(str(pth_tmp), map_location="cpu", weights_only=True)
            tensors = {k: v.contiguous() for k, v in sd.items() if isinstance(v, torch.Tensor)}
            tmp = dinov2_dest.with_name(dinov2_dest.name + ".tmp")
            save_file(tensors, str(tmp))
            tmp.replace(dinov2_dest)
            pth_tmp.unlink(missing_ok=True)
            print(f"Converted: {dinov2_dest.name} ({dinov2_dest.stat().st_size / 1e9:.2f} GB)", flush=True)

    print("=== ALL MODELS READY ===", flush=True)


if __name__ == "__main__":
    main()
