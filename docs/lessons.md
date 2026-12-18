# Lessons

Cross-cutting things worth reading before debugging anything.

1. Always read the full package list before confirming `dnf remove`. One
   seemingly unrelated removal wiped an entire NVIDIA driver stack here.
   `dnf history info <ID>` is how you find out what actually happened.

2. Ownership is not uniform across services. Most run as PUID and PGID
   1000, but AdGuard Home and the Beszel hub need `root:root`, and
   Nextcloud needs uid 33 and gid 0 applied from inside the container.
   Three different rules, and a restore resets all of them.

3. Bash line continuation and `#` comments do not mix. Delete lines from
   multi-line backslash-continued blocks, never comment them out.

4. An exit node is not a subnet route. Reaching LAN addresses over
   Tailscale needs both flags, both approvals, and DNS override enabled.

5. The reverse proxy runs in a container, so `127.0.0.1` means the proxy
   itself. Always forward to the host's real LAN address.

6. Websockets Support is the fix for "it loads but never streams or
   updates". This has come up with more than one service.

7. Match a downloaded package to the exact OS release. A build for the
   wrong version produces dependency errors that look like broken
   software but are not.

8. Measure before optimizing. A widely recommended DNS-over-HTTPS
   provider measured roughly five times slower here than a plain IP
   resolver. Generic best practice lost to local data.

9. Let Radarr and Sonarr move files into the library. Moving them by hand
   reliably ends in unmatched metadata.

10. A restore is not a working system. Expect to fix ownership, relabel
    SELinux contexts, recreate runtime-only folders, and copy compose
    files back from the compose backup, every time.

11. Keep the compose backup current and pushed to Git. The compose files
    are the actual recipe. Everything else is either replaceable data or
    covered by restic.

12. When one symptom shows up in two services at once, look for the
    shared dependency before debugging either one individually. DNS is
    usually the shared dependency.

13. Count distinct events, not log lines, before treating a hardware
    error as urgent.

14. Some problems are upstream and not yours. Metadata server outages,
    indexers refusing to sync, anti-bot bypasses getting broken. Timebox
    them and move on.

15. Back up whole directories with an exclude list, not a list of what to
    include. New services are then covered without anyone remembering to
    add them. Exclude only what can be downloaded again.

16. Restore into a staging folder, then move things into place. The new
    system's own files survive, and the old `/etc` stays around as a
    reference while you rebuild.

17. A backup script must refuse to run when its target isn't there. An
    unmounted mountpoint is just an empty folder on the root disk.

18. Never paste a secret into a command. Read it with `read -rs`, or open
    the file in an editor. A token on the command line lives on in the
    shell history.

19. A minimal install is minimal. Check what you took for granted: time
    sync, kernel headers for out-of-tree drivers, a fallback resolver.

20. A component that loads into everything can break everything. When
    unrelated games fail with different messages, look at what they
    share, here a Vulkan layer, before fixing each game.

21. Test a hypothesis before acting on it. Comparing the layer's API
    version against the loader's ruled out the obvious explanation in a
    minute.

22. Defaults run out quietly. Docker's network pool fits about 30
    stacks, and nothing warns you until the next `up` fails. Check the
    limits of a default before relying on it at scale.

23. Not everything belongs in a versioned backup. Large files that
    change wholesale every month (offline libraries, here) grow a
    no-retention repository without end; a plain mirror protects them at
    a fixed size.

24. Measure before blaming the network. One mirror served a file at
    32 KB/s while another served it at 9 MB/s, over the same connection.

25. When one container fails, run the same request in a bare test
    container. `ubuntu nvidia-smi` failing with `runtime: nvidia` but
    working with `--gpus all` moved the problem from Jellyfin to the
    runtime in two commands.

26. A setting written once and never rewritten goes stale. Nextcloud's
    PHP kept container addresses from one start, and the first reboot
    that renumbered the containers locked Apache out. Restarts couldn't
    fix it; reading the start script showed that this setup should not
    have the setting at all.
