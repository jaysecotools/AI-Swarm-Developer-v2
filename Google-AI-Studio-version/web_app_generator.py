#!/usr/bin/env python3
"""
Web App Generator - Creates React + TypeScript apps that actually work
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _bin(name: str) -> str:
    return shutil.which(name) or name


def main():
    print("=" * 60)
    print("Web App Generator")
    print("=" * 60)

    app_name = input("App name (use lowercase, numbers, and hyphens only): ").strip().lower()
    if not app_name:
        print("Error: App name cannot be empty")
        sys.exit(1)

    app_name = re.sub(r"[^a-z0-9-]", "-", app_name)
    app_name = re.sub(r"-+", "-", app_name).strip("-")
    if not app_name:
        print("Error: Invalid app name")
        sys.exit(1)

    description = input("App description: ").strip()
    if not description:
        description = "A modern web application built with React and TypeScript"

    print("\nCreating: " + app_name)
    print("Description: " + description)

    node_cmd = _bin("node")
    npm_cmd = _bin("npm")
    npx_cmd = _bin("npx")

    try:
        subprocess.run([node_cmd, "--version"], capture_output=True, check=True)
    except Exception:
        print("\nError: Node.js is not installed or not in PATH")
        sys.exit(1)

    # Create Vite React TypeScript project (non-interactive for modern create-vite,
    # with fallback for older create-vite versions).
    print("\nCreating Vite React + TypeScript project...")
    project_dir = Path.cwd() / app_name

    res = subprocess.run(
        [npx_cmd, "-y", "create-vite@latest", app_name, "--template", "react-ts", "--no-interactive"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or not project_dir.exists():
        res = subprocess.run(
            [npx_cmd, "-y", "create-vite@latest", app_name, "--template", "react-ts"],
            input="\n\n\n",
            capture_output=True,
            text=True,
        )

    if not project_dir.exists():
        print(f"Error: Failed to create project directory\n{res.stdout}\n{res.stderr}")
        sys.exit(1)

    print("Project created successfully!")

    # Install base Vite dependencies
    print("\nInstalling base dependencies...")
    subprocess.run([npm_cmd, "install"], cwd=project_dir, capture_output=True, check=True)

    # Install Tailwind CSS v3 (matches tailwind.config.js + @tailwind directives)
    print("\nInstalling Tailwind CSS v3...")
    subprocess.run(
        [npm_cmd, "install", "-D", "tailwindcss@^3", "postcss", "autoprefixer"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )
    subprocess.run(
        [npx_cmd, "tailwindcss", "init", "-p"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )

    tailwind_config = (
        '/** @type {import("tailwindcss").Config} */\n'
        "export default {\n"
        "  content: [\n"
        '    "./index.html",\n'
        '    "./src/**/*.{js,ts,jsx,tsx}",\n'
        "  ],\n"
        "  theme: {\n"
        "    extend: {},\n"
        "  },\n"
        "  plugins: [],\n"
        "};\n"
    )
    (project_dir / "tailwind.config.js").write_text(tailwind_config, encoding="utf-8")

    index_css = "@tailwind base;\n@tailwind components;\n@tailwind utilities;\n"
    (project_dir / "src/index.css").write_text(index_css, encoding="utf-8")

    # Install React Router
    print("\nInstalling React Router...")
    subprocess.run(
        [npm_cmd, "install", "react-router-dom"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )

    components_dir = project_dir / "src/components"
    components_dir.mkdir(exist_ok=True)

    custom_component = '''import { useState } from "react";

interface CustomFeatureProps {
  description: string;
}

export default function CustomFeature({ description }: CustomFeatureProps) {
  const [count, setCount] = useState(0);
  const [tasks, setTasks] = useState<string[]>([]);
  const [taskInput, setTaskInput] = useState("");

  const addTask = () => {
    if (taskInput.trim()) {
      setTasks([...tasks, taskInput.trim()]);
      setTaskInput("");
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
        <h2 className="text-2xl font-bold mb-4">About This App</h2>
        <p className="text-gray-600 mb-4">{description}</p>
        <div className="bg-blue-50 border-l-4 border-blue-500 p-4">
          <p className="text-blue-700">This is a fully functional React + TypeScript app!</p>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold mb-4">Counter</h3>
          <div className="flex items-center gap-4">
            <button
              onClick={() => setCount(count - 1)}
              className="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600"
            >
              -
            </button>
            <span className="text-2xl font-bold">{count}</span>
            <button
              onClick={() => setCount(count + 1)}
              className="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600"
            >
              +
            </button>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold mb-4">Task Manager</h3>
          <div className="flex gap-2 mb-4">
            <input
              type="text"
              value={taskInput}
              onChange={(e) => setTaskInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addTask()}
              placeholder="Enter a task..."
              className="flex-1 px-3 py-2 border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={addTask}
              className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
            >
              Add
            </button>
          </div>
          <ul className="space-y-2">
            {tasks.map((task, index) => (
              <li key={index} className="flex justify-between items-center p-2 bg-gray-50 rounded">
                <span>{task}</span>
                <button
                  onClick={() => setTasks(tasks.filter((_, i) => i !== index))}
                  className="text-red-500 hover:text-red-700"
                >
                  Delete
                </button>
              </li>
            ))}
            {tasks.length === 0 && (
              <p className="text-gray-500 text-center py-4">No tasks yet</p>
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}
'''
    (project_dir / "src/components/CustomFeature.tsx").write_text(
        custom_component, encoding="utf-8"
    )

    desc_literal = json.dumps(description)
    app_content = f'''import {{ BrowserRouter as Router, Routes, Route, Link }} from "react-router-dom";
import CustomFeature from "./components/CustomFeature";

const APP_DESCRIPTION = {desc_literal};

function Home() {{
  return <CustomFeature description={{APP_DESCRIPTION}} />;
}}

function About() {{
  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-3xl mx-auto bg-white rounded-lg shadow-lg p-8">
        <h1 className="text-3xl font-bold mb-4">About This App</h1>
        <p className="text-gray-600 mb-4">
          This application was automatically generated using a Python script.
        </p>
        <div className="bg-gray-50 p-4 rounded">
          <h2 className="font-semibold mb-2">Tech Stack:</h2>
          <ul className="list-disc list-inside space-y-1 text-gray-600">
            <li>React 18</li>
            <li>TypeScript</li>
            <li>React Router v6</li>
            <li>Tailwind CSS</li>
            <li>Vite</li>
          </ul>
        </div>
      </div>
    </div>
  );
}}

function App() {{
  return (
    <Router>
      <div>
        <nav className="bg-white shadow-md">
          <div className="container mx-auto px-4">
            <div className="flex justify-between items-center h-16">
              <div className="flex space-x-8">
                <Link to="/" className="text-gray-700 hover:text-blue-600 px-3 py-2 rounded-md transition-colors">
                  Home
                </Link>
                <Link to="/about" className="text-gray-700 hover:text-blue-600 px-3 py-2 rounded-md transition-colors">
                  About
                </Link>
              </div>
            </div>
          </div>
        </nav>
        <Routes>
          <Route path="/" element={{<Home />}} />
          <Route path="/about" element={{<About />}} />
        </Routes>
      </div>
    </Router>
  );
}}

export default App;
'''
    (project_dir / "src/App.tsx").write_text(app_content, encoding="utf-8")
    print("\nSUCCESS! Your app has been created at:", project_dir)


if __name__ == "__main__":
    main()