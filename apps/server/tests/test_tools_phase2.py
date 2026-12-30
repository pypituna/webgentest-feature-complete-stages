"""
测试 CodeAgent 工具集
验证 write_file, read_file, list_files, run_terminal 是否正常工作
"""

import asyncio
import sys
sys.path.insert(0, '/home/chenjiety/projects/webgentest/apps/server')

from app.agent.code_agent import run_code_agent
from app.ai_provider import get_provider

async def test_tools():
    """测试工具集"""
    
    test_project_id = "test-tools-phase2"
    
    # 使用默认配置（Kimi-K2.5）
    provider = get_provider()
    
    print(f"[测试] 使用模型: {provider.model}")
    print(f"[测试] 项目 ID: {test_project_id}")
    
    # Test 1: write_file
    print("\n=== Test 1: write_file ===")
    system_prompt_1 = """你是测试助手。请使用 write_file 工具写入一个测试文件。
文件路径: test-write.txt
内容: Hello from AIWebGen Phase 2 Tools Test!
完成后回复"写入成功"。"""

    result_1 = await run_code_agent(
        system_prompt=system_prompt_1,
        messages=[{"role": "user", "content": "请写入测试文件"}],
        project_id=test_project_id,
        max_iterations=3,
        max_tokens=200,
        provider=provider,
    )
    print(f"AI 回复: {result_1['reply']}")
    print(f"工具调用: {result_1['tool_calls']}")
    
    # Test 2: read_file (读取刚才写入的文件)
    print("\n=== Test 2: read_file ===")
    system_prompt_2 = """你是测试助手。请使用 read_file 工具读取刚才写入的文件。
文件路径: test-write.txt
读取后告诉我文件内容是什么。"""

    result_2 = await run_code_agent(
        system_prompt=system_prompt_2,
        messages=[{"role": "user", "content": "请读取 test-write.txt"}],
        project_id=test_project_id,
        max_iterations=3,
        max_tokens=300,
        provider=provider,
    )
    print(f"AI 回复: {result_2['reply']}")
    print(f"工具调用: {result_2['tool_calls']}")
    
    # Test 3: list_files
    print("\n=== Test 3: list_files ===")
    system_prompt_3 = """你是测试助手。请使用 list_files 工具列出项目中的所有文件。
列出后告诉我有哪些文件。"""

    result_3 = await run_code_agent(
        system_prompt=system_prompt_3,
        messages=[{"role": "user", "content": "请列出所有文件"}],
        project_id=test_project_id,
        max_iterations=3,
        max_tokens=300,
        provider=provider,
    )
    print(f"AI 回复: {result_3['reply']}")
    print(f"工具调用: {result_3['tool_calls']}")
    
    # Test 4: run_terminal (ls 命令)
    print("\n=== Test 4: run_terminal ===")
    system_prompt_4 = """你是测试助手。请使用 run_terminal 工具执行命令。
命令: ls -la
执行后告诉我输出结果。"""

    result_4 = await run_code_agent(
        system_prompt=system_prompt_4,
        messages=[{"role": "user", "content": "请执行 ls -la"}],
        project_id=test_project_id,
        max_iterations=3,
        max_tokens=500,
        provider=provider,
    )
    print(f"AI 回复: {result_4['reply']}")
    print(f"工具调用: {result_4['tool_calls']}")
    
    # 综合测试
    print("\n=== 综合测试: 写入 Vue 文件 + 读取验证 ===")
    system_prompt_5 = """你是前端开发助手。
任务：
1. 使用 write_file 工具写入一个简单的 Vue 组件文件
   - 路径: components/TestButton.vue
   - 内容: 一个简单的按钮组件，使用 Tailwind CSS
   
2. 使用 read_file 工具读取刚写入的文件，确认内容正确

3. 使用 list_files 列出项目文件

完成后回复"Vue 组件创建成功"。"""

    result_5 = await run_code_agent(
        system_prompt=system_prompt_5,
        messages=[{"role": "user", "content": "请创建 Vue 组件并验证"}],
        project_id=test_project_id,
        max_iterations=5,
        max_tokens=1000,
        provider=provider,
    )
    print(f"AI 回复: {result_5['reply']}")
    for tc in result_5['tool_calls']:
        print(f"  工具: {tc['name']}, 参数: {tc['arguments']}")
        print(f"  结果摘要: {tc['result'][:100]}...")
    
    print("\n=== 测试完成 ===")
    
    # 验证文件是否存在
    from pathlib import Path
    workspace = Path(f"/home/chenjiety/projects/webgentest/workspace/project-{test_project_id}")
    print(f"\n工作区文件:")
    for f in workspace.rglob("*"):
        if f.is_file():
            print(f"  - {f.relative_to(workspace)}")


if __name__ == "__main__":
    asyncio.run(test_tools())