# Hyphae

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

**This is a concept project** - the application is not yet implemented. This README documents the architectural vision and planned features.

## 🛠️ Development Setup (Current)

The project is currently set up as a Python project using Poetry for dependency management:

```bash
# Install dependencies
poetry install

# Run the current placeholder
poetry run python -m hyphae.main
```

## 📁 Project Structure

```
hyphae/
├── hyphae/              # Main package (placeholder)
│   ├── __init__.py
│   └── main.py          # Current placeholder entry point
├── tests/               # Test suite
├── pyproject.toml       # Project configuration
├── README.md
└── .gitignore
```

## 🎯 Planned Implementation

The implementation will be developed incrementally, with this README updated as features are built:

1. **Phase 1**: Basic Git repository management for chat
2. **Phase 2**: Terminal UI interface
3. **Phase 3**: Encryption layer
4. **Phase 4**: Advanced Git integration features
5. **Phase 5**: Peer-to-peer networking

## 🤝 Contributing

This is a conceptual project. As development progresses, contribution guidelines will be established.

---

**Hyphae**: A vision for conversations that branch out and merge together, powered by Git.