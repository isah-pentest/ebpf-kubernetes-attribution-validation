# Part A stage 0: package inventory

- files under --input: 184; archive members: 1959; undecodable (binary) members: 0; read errors: 0
- files with process_exec records: 150; process_exec records: 21480
- files with matching metric series: 264

## Key paths under process_exec (records containing each path)

| key path | type | records |
|---|---|---|
| process_exec.parent_present | bool | 21480 |
| process_exec.process | dict | 21480 |
| process_exec.process.arguments | str | 21480 |
| process_exec.process.binary | str | 21480 |
| process_exec.process.docker | str | 21480 |
| process_exec.process.exec_id | str | 21480 |
| process_exec.process.flags | str | 21480 |
| process_exec.process.ns | dict | 21480 |
| process_exec.process.ns.cgroup | dict | 21480 |
| process_exec.process.ns.cgroup.inum | int | 21480 |
| process_exec.process.ns.ipc | dict | 21480 |
| process_exec.process.ns.ipc.inum | int | 21480 |
| process_exec.process.ns.mnt | dict | 21480 |
| process_exec.process.ns.mnt.inum | int | 21480 |
| process_exec.process.ns.net | dict | 21480 |
| process_exec.process.ns.net.inum | int | 21480 |
| process_exec.process.ns.pid | dict | 21480 |
| process_exec.process.ns.pid.inum | int | 21480 |
| process_exec.process.ns.pid_for_children | dict | 21480 |
| process_exec.process.ns.pid_for_children.inum | int | 21480 |
| process_exec.process.ns.time | dict | 21480 |
| process_exec.process.ns.time.inum | int | 21480 |
| process_exec.process.ns.time.is_host | bool | 21480 |
| process_exec.process.ns.time_for_children | dict | 21480 |
| process_exec.process.ns.time_for_children.inum | int | 21480 |
| process_exec.process.ns.time_for_children.is_host | bool | 21480 |
| process_exec.process.ns.user | dict | 21480 |
| process_exec.process.ns.user.inum | int | 21480 |
| process_exec.process.ns.user.is_host | bool | 21480 |
| process_exec.process.ns.uts | dict | 21480 |
| process_exec.process.ns.uts.inum | int | 21480 |
| process_exec.process.parent_exec_id | str | 21480 |
| process_exec.process.pid | int | 21480 |
| process_exec.process.pod | dict | 20760 |
| process_exec.process.pod.container | dict | 20760 |
| process_exec.process.pod.container.id | str | 20760 |
| process_exec.process.pod.container.image | dict | 20760 |
| process_exec.process.pod.container.name | str | 20760 |
| process_exec.process.pod.container.pid | int | 20760 |
| process_exec.process.pod.container.start_time | str | 20760 |
| process_exec.process.pod.name | str | 20760 |
| process_exec.process.pod.namespace | str | 20760 |
| process_exec.process.pod.uid | str | 20760 |
| process_exec.process.start_time | str | 21480 |

## Metric series whose name contains event_cache, errors_total, parent

| metric | labels | occurrences (files x series) |
|---|---|---|
| tetragon_cri_cgidmap_resolutions_errors_total | (none) | 264 |
| tetragon_errors_total | {error="event_finalize_process_info_failed"} | 264 |
| tetragon_errors_total | {error="process_metadata_username_failed"} | 264 |
| tetragon_errors_total | {error="process_pid_tid_mismatch_clone"} | 264 |
| tetragon_errors_total | {error="process_pid_tid_mismatch_exec"} | 264 |
| tetragon_errors_total | {error="process_pid_tid_mismatch_exit"} | 264 |
| tetragon_event_cache_entries | (none) | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_EXEC"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_EXIT"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_KPROBE"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_LOADER"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_LSM"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_THROTTLE"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_TRACEPOINT"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_UPROBE"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="PROCESS_USDT"} | 264 |
| tetragon_event_cache_errors_total | {error="nil_process_pid",event_type="RATE_LIMIT_INFO"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_EXEC"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_EXIT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_KPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_LOADER"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_LSM"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_THROTTLE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_TRACEPOINT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_UPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="PROCESS_USDT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="ancestors_info",event_type="RATE_LIMIT_INFO"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_EXEC"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_EXIT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_KPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_LOADER"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_LSM"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_THROTTLE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_TRACEPOINT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_UPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="PROCESS_USDT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="parent_info",event_type="RATE_LIMIT_INFO"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_EXEC"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_EXIT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_KPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_LOADER"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_LSM"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_THROTTLE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_TRACEPOINT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_UPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="PROCESS_USDT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="pod_info",event_type="RATE_LIMIT_INFO"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_EXEC"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_EXIT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_KPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_LOADER"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_LSM"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_THROTTLE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_TRACEPOINT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_UPROBE"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="PROCESS_USDT"} | 264 |
| tetragon_event_cache_fetch_failures_total | {entry_type="process_info",event_type="RATE_LIMIT_INFO"} | 264 |
| tetragon_event_cache_fetch_retries_total | {entry_type="ancestors_info"} | 264 |
| tetragon_event_cache_fetch_retries_total | {entry_type="parent_info"} | 264 |
| tetragon_event_cache_fetch_retries_total | {entry_type="pod_info"} | 264 |
| tetragon_event_cache_fetch_retries_total | {entry_type="process_info"} | 264 |
| tetragon_event_cache_inserts_total | (none) | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="0",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="13",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="14",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="15",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="16",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="23",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="24",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="25",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="26",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="27",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="28",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="5",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="event_handler_failed",opcode="7",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="0",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="13",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="14",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="15",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="16",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="23",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="24",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="25",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="26",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="27",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="28",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="5",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="perf_empty_data",opcode="7",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="0",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="13",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="14",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="15",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="16",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="23",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="24",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="25",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="26",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="27",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="28",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="5",opstr="Undef"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Cgroup"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Clone"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Data"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Execve"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Exit"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="GenericKprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="GenericLSM"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="GenericTracepoint"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="GenericUSDT"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="GenericUprobe"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Loader"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Throttle"} | 264 |
| tetragon_handler_errors_total | {error="unknown_opcode",opcode="7",opstr="Undef"} | 264 |
| tetragon_observer_ringbuf_errors_total | (none) | 264 |
| tetragon_watcher_errors_total | {error="failed_to_get_pod",watcher="k8s"} | 264 |

## First 40 files with process_exec records

- E1-R1-HV-S1.release.tar::./export_window.jsonl: 120
- E1-R1-HV-S2.release.tar::./export_window.jsonl: 120
- E1-R1-HV-ST.release.tar::./export_window.jsonl: 120
- E1-R1-HV-W.release.tar::./export_window.jsonl: 20
- E1-R1-HV-final.release.tar::./export_final.jsonl: 380
- E1-R1-NAT-S1.release.tar::./export_window.jsonl: 120
- E1-R1-NAT-S2.release.tar::./export_window.jsonl: 120
- E1-R1-NAT-ST.release.tar::./export_window.jsonl: 120
- E1-R1-NAT-W.release.tar::./export_window.jsonl: 20
- E1-R1-NAT-final.release.tar::./export_final.jsonl: 380
- E1-R1-WSL-S1.release.tar::./export_window.jsonl: 120
- E1-R1-WSL-S2.release.tar::./export_window.jsonl: 120
- E1-R1-WSL-ST.release.tar::./export_window.jsonl: 120
- E1-R1-WSL-W.release.tar::./export_window.jsonl: 20
- E1-R1-WSL-final.release.tar::./export_final.jsonl: 380
- E1-R2-HV-S1.release.tar::./export_window.jsonl: 120
- E1-R2-HV-S2.release.tar::./export_window.jsonl: 120
- E1-R2-HV-ST.release.tar::./export_window.jsonl: 120
- E1-R2-HV-W.release.tar::./export_window.jsonl: 20
- E1-R2-HV-final.release.tar::./export_final.jsonl: 380
- E1-R2-NAT-S1.release.tar::./export_window.jsonl: 120
- E1-R2-NAT-S2.release.tar::./export_window.jsonl: 120
- E1-R2-NAT-ST.release.tar::./export_window.jsonl: 120
- E1-R2-NAT-W.release.tar::./export_window.jsonl: 20
- E1-R2-NAT-final.release.tar::./export_final.jsonl: 380
- E1-R2-WSL-S1.release.tar::./export_window.jsonl: 120
- E1-R2-WSL-S2.release.tar::./export_window.jsonl: 120
- E1-R2-WSL-ST.release.tar::./export_window.jsonl: 120
- E1-R2-WSL-W.release.tar::./export_window.jsonl: 20
- E1-R2-WSL-final.release.tar::./export_final.jsonl: 380
- E1-R3-HV-S1.release.tar::./export_window.jsonl: 120
- E1-R3-HV-S2.release.tar::./export_window.jsonl: 120
- E1-R3-HV-ST.release.tar::./export_window.jsonl: 120
- E1-R3-HV-W.release.tar::./export_window.jsonl: 20
- E1-R3-HV-final.release.tar::./export_final.jsonl: 380
- E1-R3-NAT-S1.release.tar::./export_window.jsonl: 120
- E1-R3-NAT-S2.release.tar::./export_window.jsonl: 120
- E1-R3-NAT-ST.release.tar::./export_window.jsonl: 120
- E1-R3-NAT-W.release.tar::./export_window.jsonl: 20
- E1-R3-NAT-final.release.tar::./export_final.jsonl: 380

## First 40 metric files

- E1-R1-HV-S1.release.tar::./metrics_after.txt
- E1-R1-HV-S1.release.tar::./metrics_before.txt
- E1-R1-HV-S2.release.tar::./metrics_after.txt
- E1-R1-HV-S2.release.tar::./metrics_before.txt
- E1-R1-HV-ST.release.tar::./metrics_after.txt
- E1-R1-HV-ST.release.tar::./metrics_before.txt
- E1-R1-HV-W.release.tar::./metrics_after.txt
- E1-R1-HV-W.release.tar::./metrics_before.txt
- E1-R1-HV-final.release.tar::./metrics_final.txt
- E1-R1-NAT-S1.release.tar::./metrics_after.txt
- E1-R1-NAT-S1.release.tar::./metrics_before.txt
- E1-R1-NAT-S2.release.tar::./metrics_after.txt
- E1-R1-NAT-S2.release.tar::./metrics_before.txt
- E1-R1-NAT-ST.release.tar::./metrics_after.txt
- E1-R1-NAT-ST.release.tar::./metrics_before.txt
- E1-R1-NAT-W.release.tar::./metrics_after.txt
- E1-R1-NAT-W.release.tar::./metrics_before.txt
- E1-R1-NAT-final.release.tar::./metrics_final.txt
- E1-R1-WSL-S1.release.tar::./metrics_after.txt
- E1-R1-WSL-S1.release.tar::./metrics_before.txt
- E1-R1-WSL-S2.release.tar::./metrics_after.txt
- E1-R1-WSL-S2.release.tar::./metrics_before.txt
- E1-R1-WSL-ST.release.tar::./metrics_after.txt
- E1-R1-WSL-ST.release.tar::./metrics_before.txt
- E1-R1-WSL-W.release.tar::./metrics_after.txt
- E1-R1-WSL-W.release.tar::./metrics_before.txt
- E1-R1-WSL-final.release.tar::./metrics_final.txt
- E1-R2-HV-S1.release.tar::./metrics_after.txt
- E1-R2-HV-S1.release.tar::./metrics_before.txt
- E1-R2-HV-S2.release.tar::./metrics_after.txt
- E1-R2-HV-S2.release.tar::./metrics_before.txt
- E1-R2-HV-ST.release.tar::./metrics_after.txt
- E1-R2-HV-ST.release.tar::./metrics_before.txt
- E1-R2-HV-W.release.tar::./metrics_after.txt
- E1-R2-HV-W.release.tar::./metrics_before.txt
- E1-R2-HV-final.release.tar::./metrics_final.txt
- E1-R2-NAT-S1.release.tar::./metrics_after.txt
- E1-R2-NAT-S1.release.tar::./metrics_before.txt
- E1-R2-NAT-S2.release.tar::./metrics_after.txt
- E1-R2-NAT-S2.release.tar::./metrics_before.txt
