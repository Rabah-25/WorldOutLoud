"""Pinned official llama.cpp CPU runtime and Qwen image/text weights; no inference API."""
import json,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .fetch_local_assets import fetch
from .fetch_speech_assets import ranged_fetch

REPOSITORY='Qwen/Qwen3-VL-2B-Instruct-GGUF'
REVISION='52d6c8ffea26cc873ac5ad116f8631268d7eb503'
VERSION='b12608'
RUNTIME_HASH='7f83ea573f23eb3233ccea0ef4dbcb6eb84aec4b558034e39f08270989f4c3c6'
MODEL='Qwen3VL-2B-Instruct-Q4_K_M.gguf'
PROJECTOR='mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf'
HASHES={MODEL:'089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae',PROJECTOR:'f9a68fabba69c3b81e153367b2c7521030b0fa8bb0de400c9599c8e6725f9c82'}


def main():
    # Pinned from the official release's published SHA-256; no runtime discovery/upgrade.
    name=f'llama-{VERSION}-bin-win-cpu-x64.zip'
    asset={'name':name,'browser_download_url':'https://github.com/ggml-org/llama.cpp/releases/download/'+VERSION+'/'+name,'size':25009019}
    digest=RUNTIME_HASH
    archive=Path('tools/llama/'+asset['name'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        Path('models/vlm').mkdir(parents=True,exist_ok=True)
        sizes={MODEL:1107409952,PROJECTOR:445053216}
        jobs=[pool.submit(ranged_fetch,'https://huggingface.co/'+REPOSITORY+'/resolve/'+REVISION+'/'+name,Path('models/vlm')/name,sizes[name],sha,256*1024) for name,sha in HASHES.items()]
        ranged_fetch(asset['browser_download_url'],archive,asset['size'],digest)
        for job in jobs:job.result()
    target=Path('tools/llama')/VERSION
    with zipfile.ZipFile(archive) as source:
        for name in source.namelist():
            if not (target/name).resolve().is_relative_to(target.resolve()):raise ValueError('Unsafe runtime archive path')
        source.extractall(target)
    fetch('https://raw.githubusercontent.com/ggml-org/llama.cpp/'+VERSION+'/LICENSE',target/'LICENSE')
    Path('models/vlm/provenance.json').write_text(json.dumps({'repository':REPOSITORY,'revision':REVISION,'weights':HASHES,'original':'Qwen/Qwen3-VL-2B-Instruct','license':'Apache-2.0','runtime':VERSION,'runtime_archive_sha256':digest},indent=2))
    print('Local VLM assets verified; no billed service or model execution used')

if __name__=='__main__':main()
