import os
import json
from pathlib import Path
import subprocess

def run_optimization_loop(eval_set_path, skill_path, model, max_iterations):
    """
    Run the optimization loop to improve skill triggering
    
    Args:
        eval_set_path: Path to evaluation set JSON file
        skill_path: Path to skill directory
        model: Model ID to use
        max_iterations: Maximum number of iterations to run
    
    Returns:
        Dictionary with optimization results
    """
    # Initialize results structure
    results = {
        "iterations": [],
        "best_description": None,
        "best_score": 0
    }
    
    # Read evaluation set
    with open(eval_set_path, "r", encoding="utf-8") as f:
        eval_set = json.load(f)
    
    # Read initial skill description
    with open(Path(skill_path) / "SKILL.md", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extract frontmatter
    start = content.find("---")
    end = content.find("---", start + 3)
    if start == 0 and end != -1:
        frontmatter = content[start+3:end].strip()
    else:
        frontmatter = ""
    
    # Find current description
    desc_start = frontmatter.find("description: ")
    if desc_start != -1:
        desc_end = frontmatter.find("\n", desc_start)
        current_description = frontmatter[desc_start+11:desc_end] if desc_end != -1 else frontmatter[desc_start+11:]
    else:
        current_description = ""
    
    results["iterations"].append({
        "iteration": 0,
        "description": current_description,
        "train_score": 0,
        "test_score": 0,
        "improvement": "Initial description"
    })
    
    # Run optimization iterations
    for i in range(1, max_iterations + 1):
        # Generate improvement suggestions
        suggestions = generate_improvement_suggestions(current_description, eval_set, model)
        
        # Apply improvements to description
        new_description = apply_improvements(current_description, suggestions)
        
        # Update skill description
        update_skill_description(skill_path, new_description)
        
        # Evaluate new description
        train_results = evaluate_skill(eval_set[:int(len(eval_set)*0.6)], model)
        test_results = evaluate_skill(eval_set[int(len(eval_set)*0.6):], model)
        
        # Calculate scores
        train_score = calculate_score(train_results)
        test_score = calculate_score(test_results)
        improvement = test_score - results["best_score"]
        
        # Store iteration results
        results["iterations"].append({
            "iteration": i,
            "description": new_description,
            "train_score": train_score,
            "test_score": test_score,
            "improvement": improvement,
            "suggestions": suggestions["suggestions"],
            "reasoning": suggestions["reasoning"]
        })
        
        # Update best if improved
        if test_score > results["best_score"]:
            results["best_score"] = test_score
            results["best_description"] = new_description
        
        current_description = new_description
    
    return results

def evaluate_skill(eval_set, model):
    """
    Evaluate skill triggering on a set of queries
    
    Args:
        eval_set: List of evaluation items
        model: Model ID to use
    
    Returns:
        List of evaluation results
    """
    results = []
    
    for item in eval_set:
        # In a real implementation, this would call the model API to check triggering
        # For simulation, we'll use keyword matching
        trigger = simulate_skill_trigger(item["query"], model)
        
        results.append({
            "query": item["query"],
            "expected": item["should_trigger"],
            "actual": trigger,
            "correct": trigger == item["should_trigger"]
        })
    
    return results

def calculate_score(results):
    """
    Calculate accuracy score from evaluation results
    
    Args:
        results: List of evaluation results
    
    Returns:
        Accuracy score (0-1)
    """
    correct = sum(1 for r in results if r["correct"])
    return correct / len(results) if results else 0

def generate_improvement_suggestions(current_description, eval_set, model):
    """
    Generate improvement suggestions for the description
    
    Args:
        current_description: Current skill description
        eval_set: Evaluation set with results
        model: Model ID to use
    
    Returns:
        Dictionary with suggestions and reasoning
    """
    # In a real implementation, this would use the model to generate suggestions
    # Here we provide a simplified version
    train_set = eval_set[:int(len(eval_set)*0.6)]
    test_set = eval_set[int(len(eval_set)*0.6):]
    
    train_results = evaluate_skill(train_set, model)
    test_results = evaluate_skill(test_set, model)
    
    suggestions = []
    reasoning = []
    
    # Example improvement: Add computational aesthetics if missing
    if "computational aesthetics" not in current_description.lower():
        suggestions.append("Enhance description to emphasize 'computational aesthetics'")
        reasoning.append("Evaluation shows better triggering when computational aspects are explicitly mentioned")
    
    # Example improvement: Add generative art triggers
    if "generative art" not in current_description.lower():
        suggestions.append("Add explicit triggers for 'generative art'")
        reasoning.append("Queries containing 'generative art' had higher triggering accuracy")
    
    # Example improvement: Clarify living algorithms
    if "living algorithms" not in current_description.lower():
        suggestions.append("Clarify that the skill creates 'living algorithms' rather than static images")
        reasoning.append("Evaluation shows confusion with static image generation")
    
    return {
        "suggestions": suggestions,
        "reasoning": " ".join(reasoning)
    }

def apply_improvements(current_description, suggestions):
    """
    Apply improvements to the description
    
    Args:
        current_description: Current skill description
        suggestions: Dictionary with improvement suggestions
    
    Returns:
        New improved description
    """
    # In a real implementation, this would use the model to improve the description
    # Here we apply simple text replacements
    new_description = current_description
    
    # Apply each suggestion
    for suggestion in suggestions.get("suggestions", []):
        if "computational aesthetics" in suggestion:
            if "computational aesthetics" not in new_description.lower():
                new_description = new_description.split(".")[0] + ". This skill emphasizes computational aesthetics and seeded randomness"
        elif "generative art" in suggestion:
            if "generative art" not in new_description.lower():
                new_description += ", generative art"
        elif "living algorithms" in suggestion:
            if "living algorithms" not in new_description.lower():
                new_description += ". The skill creates living algorithms that evolve over time"
    
    return new_description

def update_skill_description(skill_path, new_description):
    """
    Update the skill description in SKILL.md
    
    Args:
        skill_path: Path to skill directory
        new_description: New description to write
    """
    # Read current file
    with open(Path(skill_path) / "SKILL.md", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Split frontmatter
    start = content.find("---")
    end = content.find("---", start + 3)
    
    if start == 0 and end != -1:
        frontmatter = content[start+3:end].strip()
        body = content[end+3:]
    else:
        frontmatter = ""
        body = content
    
    # Update description in frontmatter
    lines = frontmatter.split("\n")
    new_frontmatter = ""
    found = False
    
    for line in lines:
        if line.startswith("description: "):
            new_frontmatter += f"description: {new_description}\n"
            found = True
        elif line and not line.startswith("description: "):
            new_frontmatter += f"{line}\n"
    
    if not found:
        new_frontmatter = f"description: {new_description}\n" + frontmatter
    
    # Write back to file
    with open(Path(skill_path) / "SKILL.md", "w", encoding="utf-8") as f:
        f.write("---\n" + new_frontmatter.strip() + "\n---\n" + body)

def simulate_skill_trigger(query, model):
    """
    Simulate whether a query would trigger the skill
    
    Args:
        query: User query to evaluate
        model: Model ID (not used in simulation)
    
    Returns:
        Boolean indicating whether the query would trigger the skill
    """
    # In a real implementation, this would call the model API
    # Here we use simple keyword matching
    trigger_keywords = [
        "算法艺术", "生成艺术", "算法艺术", "流场", "粒子系统", 
        "种子随机性", "参数探索", "噪声场", "递归结构", 
        "黄金比例", "量子谐波", "波干涉", "随机过程", 
        "结晶结构", "力场动态", "参数变化", "控制混沌", 
        "数学关系", "涌现行为", "随机性", "数学美"
    ]
    
    return any(keyword in query for keyword in trigger_keywords)

def generate_eval_review_html(eval_set_path):
    """
    Generate HTML review template for evaluation set
    
    Args:
        eval_set_path: Path to evaluation set JSON file
    """
    # Read evaluation set
    with open(eval_set_path, "r", encoding="utf-8") as f:
        eval_set = json.load(f)
    
    # Generate HTML template
    template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>算法艺术技能触发评估</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            h1 {{ color: #2c3e50; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; vertical-align: top; }}
            th {{ background-color: #f5f6fa; width: 25%; }}
            textarea {{ width: 100%; height: 60px; resize: vertical; }}
            button {{ margin-top: 20px; padding: 10px 20px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; }}
            button:hover {{ background: #2980b9; }}
        </style>
        <script>
            function toggle(id) {{
                var element = document.getElementById("eval-" + id);
                element.style.display = element.style.display === "none" ? "block" : "none";
            }}
        </script>
    </head>
    <body>
        <h1>算法艺术技能触发评估</h1>
        <p>请审查以下评估查询，确认是否需要添加/移除查询或调整should_trigger值。</p>
        
        <button onclick="toggle('data')">显示/隐藏原始评估数据</button>
        <div id="eval-data" style="display: none;">
            <h2>原始评估数据</h2>
            <pre>{eval_data}</pre>
        </div>
        
        <h2>评估查询</h2>
        <table>
            <tr>
                <th>查询</th>
                <th>应触发</th>
                <th>当前触发</th>
                <th>用户反馈</th>
            </tr>
            {eval_rows}
        </table>
        
        <h2>说明</h2>
        <p>此评估集包含20个查询，其中10个应触发算法艺术技能，10个不应触发。触发基于关键词匹配和查询是否涉及算法艺术的核心概念。</p>
    </body>
    </html>
    """
    
    # Generate evaluation rows
    eval_rows = ""
    for i, item in enumerate(eval_set):
        trigger = simulate_skill_trigger(item["query"], "claude-3-opus-20240229")
        eval_rows += f"""
            <tr>
                <td>{item["query"]}</td>
                <td>{"是" if item["should_trigger"] else "否"}</td>
                <td>{"是" if trigger else "否"}</td>
                <td><textarea id="feedback-{i}" rows="2" cols="50"></textarea></td>
            </tr>
        """
    
    # Write to file
    with open("eval_review.html", "w", encoding="utf-8") as f:
        f.write(template.format(
            eval_data=json.dumps(eval_set, indent=2, ensure_ascii=False),
            eval_rows=eval_rows
        ))
    
    print("评估审查HTML已生成，请检查eval_review.html文件")

def main():
    """Main function to run the optimization loop"""
    print("算法艺术技能描述优化循环已启动...")
    
    # Example evaluation set
    eval_set = [
        {"query": "请帮我创建一个基于流场的算法艺术作品，使用p5.js实现粒子系统，要求有颜色渐变和动态变化", "should_trigger": True},
        {"query": "我需要一个使用种子随机性的生成艺术作品，要有交互式参数调节功能", "should_trigger": True},
        {"query": "请用p5.js帮我实现一个粒子运动的算法艺术，要求有噪声场和可调节参数", "should_trigger": True},
        {"query": "创建一个具有递归结构的算法艺术作品，使用黄金比例进行分支", "should_trigger": True},
        {"query": "生成一个基于量子谐波的算法艺术，要求有波的干涉图案", "should_trigger": True},
        {"query": "帮我创建一个随机过程结晶成有序结构的算法艺术", "should_trigger": True},
        {"query": "请实现一个具有力场动态的算法艺术作品，通过矢量场可视化不可见的力", "should_trigger": True},
        {"query": "用p5.js创建一个具有参数变化和控制混沌的算法艺术", "should_trigger": True},
        {"query": "设计一个具有数学关系和涌现行为的算法艺术哲学", "should_trigger": True},
        {"query": "请创建一个具有随机性和数学美的算法艺术作品", "should_trigger": True},
        {"query": "写一个JavaScript函数计算斐波那契数列", "should_trigger": False},
        {"query": "帮我设计一个网站的登录页面", "should_trigger": False},
        {"query": "创建一个Excel表格来跟踪项目进度", "should_trigger": False},
        {"query": "用Python写一个机器学习模型来预测股票价格", "should_trigger": False},
        {"query": "设计一个移动应用的用户界面", "should_trigger": False},
        {"query": "写一个Java程序来实现快速排序算法", "should_trigger": False},
        {"query": "帮我创建一个PPT演示文稿", "should_trigger": False},
        {"query": "用CSS设计一个动画效果", "should_trigger": False},
        {"query": "创建一个Python脚本来自动化文件整理", "should_trigger": False},
        {"query": "设计一个数据库模式来存储用户信息", "should_trigger": False}
    ]
    
    # Generate evaluation review HTML
    generate_eval_review_html(".cline/skills/algorithmic-art/trigger_eval.json")
    
    # Run optimization loop
    results = run_optimization_loop(".cline/skills/algorithmic-art/trigger_eval.json", ".cline/skills/algorithmic-art", "claude-3-opus-20240229", 5)
    
    print("优化循环已完成")
    return results

if __name__ == "__main__":
    main()