from unittest.mock import patch

import pytest

from agentguard.execution.docker_runtime import (
    ContainerRuntimeError,
    DockerRuntime,
    launch_with_deadline,
)
from agentguard.security.policy import SecurityPolicy


@pytest.mark.docker
def test_timeout_removes_container():
    runtime = DockerRuntime()

    original_command = runtime._docker_create_command
    created_names = []
    launch_phases = []

    def observed_launch(*args, **kwargs):
        command = kwargs['command']
        launch_phases.append(command[1])
        return launch_with_deadline(*args, **kwargs)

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
                policy=SecurityPolicy(
                    execution_mode="isolated",
                    timeout_seconds=1,
                ),
            )

    assert created_names
    message = str(caught.value)
    if message == ('Container creation consumed the execution deadline; '
                   'container startup was not attempted.'):
        assert 'start' not in launch_phases
    else:
        assert 'timed out' in message
    assert launch_phases.count('create') == 1
    assert launch_phases.count('start') <= 1
    assert 'cleanup could not be verified' not in message.lower()
    # A timeout exception alone does not prove that execution stopped.
    assert runtime._inspect_container_state(created_names[0]) is None
