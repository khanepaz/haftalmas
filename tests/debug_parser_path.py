# -*- coding: utf-8 -*-

import os

test_file = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(test_file))

modules_path = os.path.join(project_root, "modules")
ai_core_path = os.path.join(modules_path, "ai-core")
parser_path = os.path.join(ai_core_path, "tool_call_parser.py")

print("=" * 60)
print("CURRENT DIRECTORY:")
print(os.getcwd())

print("\nTEST FILE:")
print(test_file)

print("\nPROJECT ROOT:")
print(project_root)

print("\nMODULES EXISTS:")
print(os.path.exists(modules_path))

print("\nAI-CORE EXISTS:")
print(os.path.exists(ai_core_path))

print("\nPARSER PATH:")
print(parser_path)

print("\nPARSER EXISTS:")
print(os.path.exists(parser_path))

print("\nFILES INSIDE AI-CORE:")
if os.path.exists(ai_core_path):
    for name in os.listdir(ai_core_path):
        print(repr(name))

print("\nFILES INSIDE MODULES:")
if os.path.exists(modules_path):
    for name in os.listdir(modules_path):
        print(repr(name))

print("=" * 60)