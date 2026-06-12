# Contributing to Play.Infra

First off, thank you for considering contributing to Play.Infra! It's people like you that make it such a great tool.

## Setting Up Your Local Environment

1. **Fork & Clone**
   Fork the repository on GitHub, then clone your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Play.Infra.git
   cd Play.Infra
   ```

2. **Create a Virtual Environment**
   We recommend using `venv` to keep dependencies isolated:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the App Locally**
   Start the FastAPI development server:
   ```bash
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   Navigate to `http://localhost:8000` to view the app!

## Coding Style

- We use **PEP 8** for Python formatting. 
- Please keep HTML templates clean and maintain the existing Tailwind CSS structures.
- Comment your logic, especially when dealing with async agent streams or new SDK integrations.

## 🧪 SDK Prompt Verification Checklist

Verify Skills access via prompt:
* Sample prompt: Use Agent Skill /hello-world and share response
* Note: hello-world is a diagnostic skill created just to check if Skills are working fine (make sure it is enabled, i.e., checked in the Skills Modal menu). 

Verify AWS access integration in Harness SDK via prompt:
* Sample prompt: Use AWS CLI and list SQS queues in my account

Verify Kubectl access integration in Harness SDK via prompt:
* Sample prompt: Use kubectl and find the number of pods in this <namespace> namespace

Verify GitHub access integration in Harness SDK via prompt (verify github.com + ghe + toggle inherit github environment vars):
* Sample prompt: List repos I have that are forked

------------------------------
## 💻 Test Matrix Execution

Test these prompts across:

### 1. Local Environment
* Copilot SDK, Antigravity SDK, Claude Agent SDK, Cursor SDK

### 2. Dockerized App
* Copilot SDK, Antigravity SDK, Claude Agent SDK, Cursor SDK

------------------------------

## Submitting a Pull Request (PR)

1. Create a new branch for your feature or bugfix (`git checkout -b feature/my-cool-feature`).
2. Make your changes and test them locally.
3. Commit your changes with a clear, descriptive commit message.
4. Push your branch to your fork (`git push origin feature/my-cool-feature`).
5. Open a Pull Request against the `main` branch of this repository.

We will review your PR as quickly as possible. Thanks again!
