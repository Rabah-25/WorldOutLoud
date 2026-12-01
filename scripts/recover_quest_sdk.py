"""Recover the pinned public SDK download on Windows; no headset operations."""

import json
import subprocess
import tarfile
from pathlib import Path

from scripts.range_download import ranged_fetch


def main():
    root = Path(__file__).resolve().parents[1]
    archive = root / "tmp/meta-sdk-cache/core-unity-85.tgz"
    ranged_fetch(
        "https://download.packages.unity.com/com.meta.xr.sdk.core/-/com.meta.xr.sdk.core-85.0.0.tgz",
        archive,
        151930622,
        "13858b25908ef81c983dd09baefd9f68e9425919f5ce6b6539a68b2cee3f5835",
    )
    with tarfile.open(archive) as source:
        package = json.load(source.extractfile("package/package.json"))
        assert (
            package["name"] == "com.meta.xr.sdk.core" and package["version"] == "85.0.0"
        ), "Wrong SDK identity"
    # shortcut: this cache schema is verified for Unity 6000.3; revisit on Editor upgrades.
    script = r"""
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const cacache=require(path.join(path.dirname(process.execPath),'node_modules/npm/node_modules/cacache'));
const bytes=fs.readFileSync(process.argv[1]);
const sha1='f8b4cfb2789f06cb55ea30b9a379bf52c98d1af3';
if(bytes.length!==151930622||crypto.createHash('sha1').update(bytes).digest('hex')!==sha1||crypto.createHash('sha256').update(bytes).digest('hex')!=='13858b25908ef81c983dd09baefd9f68e9425919f5ce6b6539a68b2cee3f5835')throw Error('SDK integrity mismatch');
const cache=path.join(process.env.LOCALAPPDATA,'Unity/cache/upm/db');
if(!fs.existsSync(path.join(cache,'index-v5')))throw Error('Initialize the pinned Unity project package cache first');
cacache.put(cache,'package-tarball|com.meta.xr.sdk.core|85.0.0|'+sha1,bytes,{algorithms:['sha1'],integrity:'sha1-'+Buffer.from(sha1,'hex').toString('base64')}).then(()=>console.log('Verified Core 85.0.0 preloaded; rerun the Unity build')).catch(e=>{console.error(e.message);process.exitCode=1;});
"""
    subprocess.run(["node", "-e", script, str(archive)], check=True)


if __name__ == "__main__":
    main()
