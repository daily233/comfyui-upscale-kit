"""Download SeedVR2 3B INT8 + VAE and VOSR 2.0 (1.4B) weights into ComfyUI/models."""
import argparse
import os
from pathlib import Path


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
        help="Use https://hf-mirror.com for faster downloads in China",
    )
    parser.add_argument(
        "--only",
        choices=["all", "seedvr2", "vosr2"],
        default="all",
        help="Download only a subset of models",
    )
    args = parser.parse_args()

    if args.mirror:
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
        print("Using HuggingFace mirror: https://hf-mirror.com", flush=True)

    import torch
    from huggingface_hub import hf_hub_download
    from safetensors.torch import save_file

    models_dir = Path(args.models_dir).resolve()
    models_dir.mkdir(parents=True, exist_ok=True)

    if args.only in ("all", "seedvr2"):
        print("=== [1/2] Downloading SeedVR2 3B INT8 & VAE (Comfy-Org/SeedVR2) ===", flush=True)
        for repo_file in [
            "diffusion_models/seedvr2_3b_int8_convrot.safetensors",
            "vae/seedvr2_ema_vae_fp16.safetensors",
        ]:
            target = models_dir / repo_file
            if target.is_file():
                print(f"Already exists: {target}", flush=True)
                continue
            p = hf_hub_download("Comfy-Org/SeedVR2", repo_file, local_dir=str(models_dir))
            print(f"Downloaded: {p} ({Path(p).stat().st_size / 1e9:.2f} GB)", flush=True)

    if args.only in ("all", "vosr2"):
        print("=== [2/2] Downloading VOSR 2.0 1.4B bundle (CSWRY/VOSR) ===", flush=True)
        vosr_root = models_dir / "vosr2"
        bundle_dir = vosr_root / "VOSR2"
        vae_dir = bundle_dir / "Qwen-Image-vae-2d"
        vae_dir.mkdir(parents=True, exist_ok=True)

        for repo_file in ["VOSR2/args.json", "VOSR2/checkpoints/ema_model.safetensors"]:
            target = vosr_root / repo_file
            if target.is_file():
                print(f"Already exists: {target}", flush=True)
                continue
            p = hf_hub_download("CSWRY/VOSR", repo_file, local_dir=str(vosr_root))
            print(f"Downloaded: {p} ({Path(p).stat().st_size / 1e9:.2f} GB)", flush=True)

        for repo_file in [
            "Qwen-Image-vae-2d/config.json",
            "Qwen-Image-vae-2d/diffusion_pytorch_model.safetensors",
        ]:
            target = bundle_dir / repo_file
            if target.is_file():
                print(f"Already exists: {target}", flush=True)
                continue
            p = hf_hub_download("CSWRY/VOSR", repo_file, local_dir=str(bundle_dir))
            print(f"Downloaded: {p} ({Path(p).stat().st_size / 1e9:.2f} GB)", flush=True)

        dinov2_dest = bundle_dir / "dinov2_vitl14.safetensors"
        if dinov2_dest.is_file():
            print(f"Already exists: {dinov2_dest}", flush=True)
        else:
            pth = hf_hub_download("CSWRY/VOSR", "torch_cache/checkpoints/dinov2_vitl14_pretrain.pth")
            print(f"Converting {pth} -> {dinov2_dest} ...", flush=True)
            sd = torch.load(pth, map_location="cpu", weights_only=True)
            tensors = {k: v.contiguous() for k, v in sd.items() if isinstance(v, torch.Tensor)}
            tmp = dinov2_dest.with_name(dinov2_dest.name + ".tmp")
            save_file(tensors, str(tmp))
            tmp.replace(dinov2_dest)
            print(f"Converted: {dinov2_dest} ({dinov2_dest.stat().st_size / 1e9:.2f} GB)", flush=True)

    print("=== ALL MODELS READY ===", flush=True)


if __name__ == "__main__":
    main()
