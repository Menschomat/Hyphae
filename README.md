# Hyphae
<p align="center">
  <img src="assets/hyphaesmall.webp" alt="Hyphae Banner">
</p>



**A Git-based chat system concept with terminal UI, encryption, and full Git workflow integration**

Hyphae is a conceptual chat application that aims to leverage Git's powerful version control capabilities to create a distributed, offline-capable chat platform. The vision is to transform Git branches into chatrooms and enable seamless collaboration through familiar Git workflows.

## 🚀 Concept Overview

Hyphae reimagines chat systems by using Git as the underlying protocol and storage mechanism:

- **Git-Based Architecture**: Every chat is a Git repository, every conversation a commit
- **Terminal UI**: Beautiful, intuitive terminal interface for seamless chat experience
- **End-to-End Encryption**: Secure messaging with built-in encryption
- **Branch-Based Chatrooms**: Create chatrooms as Git branches, merge conversations
- **Full Git Integration**: Leverage branching, merging, and version control for conversations
- **Offline Capable**: Chat without internet connection, sync when online
- **Distributed**: No central server required - peer-to-peer communication

## 🏗️ Architectural Vision

The concept transforms Git concepts into chat features:

| Git Concept | Hyphae Feature |
|-------------|----------------|
| Repository | Chat workspace |
| Branch | Chatroom |
| Commit | Message |
| Merge | Combine conversations |
| Push/Pull | Sync with remote |
| Fork | Create chat copy |

## 🔒 Security & Encryption Concept

The vision includes end-to-end encryption:
- Each message encrypted before commit
- Public/private key pairs for user authentication
- Secure key exchange using Git's SSH/GPG infrastructure
- Optional GPG signing for message verification

## 🌐 Offline & Distributed Vision

- **Offline Messaging**: Compose and queue messages while offline
- **Automatic Sync**: Messages sync when connection is restored
- **Peer Discovery**: Find and connect to other Hyphae users
- **Conflict Resolution**: Git's merge conflict resolution for chat synchronization

## 📋 Current Status

**Development in Progress** - The application now includes a basic Textual TUI interface for chat functionality. This represents the first implementation phase of the Hyphae vision.

### ✅ Implemented Features
- **Textual TUI Interface**: Modern terminal user interface built with Textual
- **Basic Chat Interface**: Message input and display functionality
- **Git Integration Ready**: Architecture prepared for Git-based storage
- **Command Line Interface**: Both TUI and CLI modes available

### 🚧 Planned Features
- Git repository integration for message storage
- Branch-based chatroom management
- End-to-end encryption
- Peer-to-peer networking
- Offline capability

## 🛠️ Development Setup (Current)

The project is currently set up as a Python project using Poetry for dependency management:

```bash
# Install dependencies (includes Textual)
poetry install

# Run the Textual TUI interface (default)
poetry run python -m hyphae.main

# Or explicitly launch TUI
poetry run python -m hyphae.main --tui

# Show version information
poetry run python -m hyphae.main --version

# CLI mode (placeholder for future)
poetry run python -m hyphae.main --cli
```

### 🖥️ Textual TUI Controls
- **Type messages** in the input field and press Enter or click Send
- **Ctrl+N**: Create new chat (placeholder)
- **Ctrl+Q**: Quit application
- **F1**: Show help information
## 📁 Project Structure


```
hyphae/
├── hyphae/              # Main package
│   ├── __init__.py
│   ├── main.py          # Entry point with CLI/TUI modes
│   ├── app.py           # Textual TUI application
│   └── styles.css       # External CSS styles for TUI
├── tests/               # Test suite
├── pyproject.toml       # Project configuration (with Textual)
├── README.md
└── .gitignore
```

## 🎯 Implementation Progress

The implementation is being developed incrementally:

### ✅ Phase 2: Terminal UI Interface
- **Status**: COMPLETED
- **Features**: Textual TUI with chat interface, message display, input handling

### 🔄 Phase 1: Basic Git Repository Management
- **Status**: IN PROGRESS
- **Features**: Git integration for message storage, branch-based chatrooms

### 📋 Phase 3: Encryption Layer
- **Status**: PLANNED
- **Features**: End-to-end encryption, key management

### 📋 Phase 4: Advanced Git Integration
- **Status**: PLANNED
- **Features**: Merge conversations, conflict resolution

### 📋 Phase 5: Peer-to-Peer Networking
- **Status**: PLANNED
- **Features**: Distributed chat, offline capability

## 🤝 Contributing

This is a conceptual project. As development progresses, contribution guidelines will be established.

---

**Hyphae**: A vision for conversations that branch out and merge together, powered by Git.