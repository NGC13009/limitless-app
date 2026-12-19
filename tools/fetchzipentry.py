#!/usr/bin/env python3
"""使用 HTTP Range 请求从远程 ZIP 中下载单个条目。"""
import sys, urllib.request, struct, zlib, os


def get_range(url, start, end, timeout=300):
    last = None
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if len(data) != end - start + 1:
                raise IOError(f"short read {len(data)} != {end - start + 1}")
            return data
        except Exception as e:
            last = e
            print(f"  retry {attempt} for range {start}-{end}: {e}", flush=True)
            import time
            time.sleep(min(10, 2 ** attempt))
    raise last


def main(url, entry, out_path):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        total = int(r.headers["Content-Length"])
    tail_start = max(0, total - 262144)
    tail = get_range(url, tail_start, total - 1)
    pos = tail.rfind(b"PK\x05\x06")
    if pos < 0:
        raise SystemExit("EOCD not found")
    _, _, _, _, _, cd_size, cd_off, _ = struct.unpack("<4sHHHHIIH", tail[pos:pos + 22])
    cd = get_range(url, cd_off, cd_off + cd_size - 1)
    i = 0
    found = None
    while i + 46 <= len(cd):
        if cd[i:i + 4] != b"PK\x01\x02":
            break
        (sig, ver, verneed, flag, comp, mt, md, crc, csize, usize,
         fnlen, exlen, comlen, disk, istart, ext, off) = struct.unpack(
            "<4sHHHHHHIIIHHHHHII", cd[i:i + 46])
        fn = cd[i + 46:i + 46 + fnlen].decode("utf-8", "replace")
        if fn == entry:
            found = (comp, csize, usize, off)
            break
        i += 46 + fnlen + exlen + comlen
    if not found:
        raise SystemExit(f"entry not found: {entry}")
    comp, csize, usize, off = found
    lh = get_range(url, off, off + 29)
    if lh[:4] != b"PK\x03\x04":
        raise SystemExit("bad local header")
    fnlen, exlen = struct.unpack("<HH", lh[26:30])
    data_start = off + 30 + fnlen + exlen
    print(f"{entry}: {csize} compressed, {usize} bytes, offset {data_start}", flush=True)
    tmp = out_path + ".part"
    dec = zlib.decompressobj(-15) if comp == 8 else None
    with open(tmp, "wb") as f:
        done = 0
        step = 2 * 1024 * 1024
        while done < csize:
            end = min(csize - 1, done + step - 1)
            chunk = get_range(url, data_start + done, data_start + end, timeout=600)
            if not chunk:
                raise SystemExit("short read")
            if comp == 0:
                f.write(chunk)
            elif comp == 8:
                f.write(dec.decompress(chunk))
            else:
                raise SystemExit(f"unsupported compression {comp}")
            done += len(chunk)
            print(f"  {done}/{csize} ({done*100//csize}%)", flush=True)
        if dec is not None:
            f.write(dec.flush())
    os.replace(tmp, out_path)
    print("done", out_path, os.path.getsize(out_path), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
