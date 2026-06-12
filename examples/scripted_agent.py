"""Run the scripted baseline across every built-in task."""

from mini_support_agent_env import SupportEnv, available_tasks, load_task
from mini_support_agent_env.agents import run_scripted_agent


def main() -> None:
    for task_id in available_tasks():
        task = load_task(task_id)
        env = SupportEnv(task)
        score = run_scripted_agent(env)
        print(f"{task_id}: {score.score:.1f}")


if __name__ == "__main__":
    main()
