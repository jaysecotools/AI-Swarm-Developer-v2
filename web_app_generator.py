#!/usr/bin/env python3
"""
Web App Generator - Creates React + TypeScript apps that actually work
"""

import subprocess
import sys
import re
import os
from pathlib import Path

def main():
    print("="*60)
    print("Web App Generator")
    print("="*60)
    
    # Get app info
    print("\nApp Configuration")
    print("-"*40)
    
    app_name = input("App name (use lowercase, numbers, and hyphens only): ").strip().lower()
    
    # Validate and clean app name
    if not app_name:
        print("Error: App name cannot be empty")
        sys.exit(1)
    
    app_name = re.sub(r'[^a-z0-9-]', '-', app_name)
    app_name = re.sub(r'-+', '-', app_name).strip('-')
    
    if not app_name:
        print("Error: Invalid app name")
        sys.exit(1)
    
    description = input("App description: ").strip()
    if not description:
        description = "A modern web application built with React and TypeScript"
    
    print("\nCreating: " + app_name)
    print("Description: " + description)
    
    # Check if Node.js is installed
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
    except:
        print("\nError: Node.js is not installed or not in PATH")
        print("   Download and install Node.js from: https://nodejs.org/")
        sys.exit(1)
    
    # Create Vite React TypeScript project
    print("\nCreating Vite React + TypeScript project...")
    
    # Use npx to create the project
    create_cmd = ["npx", "create-vite@latest", app_name, "--template", "react-ts"]
    
    # Run in non-interactive mode by providing empty input
    process = subprocess.Popen(
        create_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Send empty input to accept defaults
    process.communicate(input="\n")
    
    if process.returncode != 0 and process.returncode is not None:
        print("Warning: Project creation had issues, but continuing...")
    
    project_dir = Path.cwd() / app_name
    
    if not project_dir.exists():
        print("Error: Failed to create project directory")
        sys.exit(1)
    
    print("Project created successfully!")
    
    # Install Tailwind CSS
    print("\nInstalling Tailwind CSS...")
    
    subprocess.run(
        ["npm", "install", "-D", "tailwindcss", "postcss", "autoprefixer"],
        cwd=project_dir,
        capture_output=True
    )
    
    # Initialize Tailwind
    subprocess.run(["npx", "tailwindcss", "init", "-p"], cwd=project_dir, capture_output=True)
    
    # Configure Tailwind
    tailwind_config = '/** @type {import("tailwindcss").Config} */\nexport default {\n  content: [\n    "./index.html",\n    "./src/**/*.{js,ts,jsx,tsx}",\n  ],\n  theme: {\n    extend: {},\n  },\n  plugins: [],\n}\n'
    (project_dir / "tailwind.config.js").write_text(tailwind_config)
    
    # Update index.css to include Tailwind
    index_css = '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n'
    (project_dir / "src/index.css").write_text(index_css)
    
    # Install React Router
    print("\nInstalling React Router...")
    subprocess.run(["npm", "install", "react-router-dom"], cwd=project_dir, capture_output=True)
    
    # Create components directory
    components_dir = project_dir / "src/components"
    components_dir.mkdir(exist_ok=True)
    
    # Create custom component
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
              onKeyPress={(e) => e.key === "Enter" && addTask()}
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
    
    # Replace the description placeholder
    custom_component = custom_component.replace("{description}", description)
    (project_dir / "src/components/CustomFeature.tsx").write_text(custom_component)
    
    # Update App.tsx
    app_content = '''import { BrowserRouter as Router, Routes, Route, Link } from "react-router-dom";
import CustomFeature from "./components/CustomFeature";

function Home() {
  return <CustomFeature description="''' + description + '''" />;
}

function About() {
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
}

function App() {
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
          <Route path="/" element={<Home />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
'''
    
    (project_dir / "src/App.tsx").write_text(app_content)
    
    # Print success message
    print("\n" + "="*60)
    print("SUCCESS! Your app has been created!")
    print("="*60)
    print("\nProject location: " + str(project_dir))
    print("\nTO RUN YOUR APP:")
    print("  cd " + app_name)
    print("  npm install")
    print("  npm run dev")
    print("\nThe app will open at http://localhost:5173")
    print("\nIMPORTANT: Do NOT double-click index.html - React apps need a development server!")
    print("Always use 'npm run dev' to run the app.")
    print("="*60)

if __name__ == "__main__":
    main()