from unittest.mock import patch

import pytest

from agentguard.execution.docker_runtime import (
    ContainerRuntimeError,
    DockerRuntime,
    launch_with_deadline,
)
from agentguard.execution.process_launcher import LaunchHandle, ProcessLaunchTimeout
from agentguard.security.policy import SecurityPolicy


@pytest.mark.docker
def test_timeout_removes_container():
    _assert_timeout_cleanup(SecurityPolicy(execution_mode="isolated", timeout_seconds=1))


@pytest.mark.docker
def test_start_launcher_deadline_removes_created_container():
    # Real create/inspect/remove. Only the launch failure is injected.
    _assert_timeout_cleanup(SecurityPolicy(execution_mode="isolated"), inject_start=True)


def _assert_timeout_cleanup(policy, *, inject_start=False):
    runtime = DockerRuntime()

    original_command = runtime._docker_create_command
    created_names = []
    launch_phases = []
    launch_timeouts = []

    def observed_launch(*args, **kwargs):
        command = kwargs['command']
        launch_phases.append(command[1])
        try:
            if inject_start and command[1] == 'start':
                handle = LaunchHandle()
                handle.cancel()
                handle.finished.set()
                raise ProcessLaunchTimeout(handle)
            return launch_with_deadline(*args, **kwargs)
        except ProcessLaunchTimeout as error:
            launch_timeouts.append(error.handle)
            raise

    def slow_command(container_name, policy):
        created_names.append(container_name)
        command = original_command(container_name, policy)

        # Container oluşturulurken normal worker yerine
        # 3 saniye bekleyen bir Python süreci tanımlıyoruz.
        command[-1:] = [
            "python:3.11-slim",
            "python",
            "-c",
            "import time; time.sleep(3)",
        ]

        return command

    with patch.object(
        runtime,
        "_docker_create_command",
        side_effect=slow_command,
    ), patch('agentguard.execution.docker_runtime.launch_with_deadline',
             side_effect=observed_launch):
        with pytest.raises(
            ContainerRuntimeError,
        ) as caught:
            runtime.run_request(
                request={
                    "protocol_version": 1,
                    "scenario_name": "timeout-test",
                },
                policy=policy,
            )

    assert len(created_names) == 1
    message = str(caught.value)
    if inject_start or launch_timeouts:
        # A late launcher or an unverifiable state must still fail this test.
        assert launch_phases == ['create', 'start']
        assert len(launch_timeouts) == 1
        handle = launch_timeouts[0]
        assert handle.cancelled.is_set() and handle.finished.is_set()
        assert message == (
            'Docker CLI launch exceeded its deadline. '
            'Observed container state before cleanup: created.'
        )
    elif message == ('Container creation consumed the execution deadline; '
                   'container startup was not attempted.'):
        assert 'start' not in launch_phases
    else:
        assert 'timed out' in message
    assert launch_phases.count('create') == 1
    assert launch_phases.count('start') <= 1
    assert 'cleanup could not be verified' not in message.lower()
    # A timeout exception alone does not prove that execution stopped.
    assert runtime._inspect_container_state(created_names[0]) is None
