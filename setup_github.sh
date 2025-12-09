#!/bin/bash
# Quick GitHub Setup Script
# Run this after creating the repository on GitHub

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}CogniRule GitHub Repository Setup${NC}"
echo -e "${BLUE}========================================${NC}"

# Check if we're in the right directory
if [ ! -f "README.md" ]; then
    echo "Error: Please run this from the CogniRule directory"
    exit 1
fi

# Check git status
echo -e "\n${GREEN}✓${NC} Checking Git status..."
git status

# Add remote
echo -e "\n${GREEN}►${NC} Adding GitHub remote..."
git remote add origin https://github.com/tselva-code/CogniRule.git

# Rename branch to main
echo -e "\n${GREEN}►${NC} Renaming branch to main..."
git branch -M main

# Push to GitHub
echo -e "\n${GREEN}►${NC} Pushing to GitHub..."
git push -u origin main

echo -e "\n${BLUE}========================================${NC}"
echo -e "${GREEN}✓ Repository successfully pushed!${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "\nView your repository at:"
echo -e "${BLUE}https://github.com/tselva-code/CogniRule${NC}"
