"""Anchor shutdown checks to an open /proc directory on pre-pidfd kernels."""
import os
import signal
import time


def _read(fd, name):
    child = os.open(name, os.O_RDONLY, dir_fd=fd)
    try:
        data = b''
        while block := os.read(child, 65536):
            data += block
        return data
    finally:
        os.close(child)


def _alive(fd):
    try:
        state = _read(fd, 'stat').decode().rsplit(')', 1)[1].split()[0]
        return state not in {'Z', 'X'}
    except (FileNotFoundError, ProcessLookupError):
        return False


def stop_owned(records, timeout=35):
    """Verify argv before signalling, then follow that process through shutdown.

    An open proc directory stays tied to its original process. Reading through
    it cannot silently switch to a reused numeric PID. Shutdown may clear or
    change argv before the process becomes a zombie, so subsequent waits use
    this anchored process state rather than another command-line comparison.
    """
    handles = []
    try:
        for record in records:
            pid = record['pid']
            try:
                fd = os.open(f'/proc/{pid}', os.O_RDONLY | os.O_DIRECTORY)
            except (FileNotFoundError, ProcessLookupError):
                continue
            handles.append((fd, pid))
            if not _alive(fd):
                continue
            try:
                argv = _read(fd, 'cmdline').rstrip(b'\0').decode().split('\0')
            except (FileNotFoundError, ProcessLookupError):
                continue
            if not _alive(fd):
                continue
            if argv != record['argv']:
                raise RuntimeError('PID identity changed before shutdown; refusing to signal')
            try:
                group = os.getpgid(pid)
            except ProcessLookupError:
                continue
            if group != pid:
                raise RuntimeError('Owned server is not its process-group leader')
            if _alive(fd):
                try:
                    os.killpg(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        deadline = time.monotonic() + timeout
        while any(_alive(fd) for fd, _ in handles) and time.monotonic() < deadline:
            time.sleep(.1)
        for fd, pid in handles:
            if _alive(fd):
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        deadline = time.monotonic() + 5
        while any(_alive(fd) for fd, _ in handles) and time.monotonic() < deadline:
            time.sleep(.1)
        if any(_alive(fd) for fd, _ in handles):
            raise RuntimeError('Owned process did not exit after SIGKILL')
    finally:
        for fd, _ in handles:
            os.close(fd)
    time.sleep(2)
