"""Regression for status polling during PIE; no engine or user data required."""
import ast
import os
import time
import types
import unittest
from pathlib import Path
from unittest.mock import Mock

SOURCE=Path(__file__).resolve().parents[1]/'Content/Python/wayfarer_bridge.py'

class BridgeStateTests(unittest.TestCase):
    def setUp(self):
        tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
        functions=[node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ('state','ready')]
        self.play=False
        self.game=Mock();self.game.get_path_name.return_value='/Game/Wayfarer/Maps/UEDPIE_0_WayfarerPlay.WayfarerPlay'
        self.editor_world=Mock();self.editor_world.get_path_name.return_value='/Game/Wayfarer/Maps/WayfarerPlay.WayfarerPlay'
        self.editor=Mock()
        def editor_world():
            if self.play:raise AssertionError('GetEditorWorld called during PIE')
            return self.editor_world
        self.editor.get_editor_world.side_effect=editor_world
        self.editor.get_game_world.side_effect=lambda:self.game
        self.level=Mock();self.level.is_in_play_in_editor.side_effect=lambda:self.play
        self.dirty=Mock()
        def dirty():
            if self.play:raise AssertionError('Dirty package query called during PIE')
            return []
        self.dirty.get_dirty_map_packages.side_effect=dirty
        self.dirty.get_dirty_content_packages.side_effect=dirty
        self.api=types.SimpleNamespace(LevelEditorSubsystem='level',UnrealEditorSubsystem='editor',EditorLoadingAndSavingUtils=self.dirty)
        self.api.get_editor_subsystem=lambda kind:self.level if kind=='level' else self.editor
        self.g={'U':self.api,'os':os,'time':time,'COMMANDLET':False,'MAP':'/Game/Wayfarer/Maps/WayfarerPlay'}
        exec(compile(ast.Module(body=functions,type_ignores=[]),str(SOURCE),'exec'),self.g)
    def test_editor_status_still_reports_real_dirty_packages(self):
        package=Mock();package.get_name.return_value='/Game/Unsaved'
        self.dirty.get_dirty_content_packages.side_effect=lambda:[package]
        state=self.g['state']();self.assertFalse(state['play']);self.assertTrue(state['dirtyStateKnown'])
        self.assertEqual(state['dirtyAssets'],['/Game/Unsaved'])
        with self.assertRaisesRegex(ValueError,'Unsaved'):self.g['ready']()
    def test_play_heartbeat_uses_safe_world_api(self):
        self.play=True
        for _ in range(3):
            state=self.g['state']();self.assertTrue(state['play']);self.assertFalse(state['dirtyStateKnown'])
            self.assertIn('UEDPIE',state['map'])
        self.editor.get_editor_world.assert_not_called();self.dirty.get_dirty_map_packages.assert_not_called()
    def test_play_mutations_remain_rejected(self):
        self.play=True
        with self.assertRaisesRegex(ValueError,'Play mode active'):self.g['ready']()
        self.editor.get_editor_world.assert_not_called()
    def test_tearing_down_play_world_still_blocks_writes(self):
        self.play=True;self.game=None
        self.assertEqual(self.g['state']()['map'],'')
        with self.assertRaisesRegex(ValueError,'Play mode active'):self.g['ready']()
    def test_commandlet_does_not_require_play_subsystem(self):
        self.g['COMMANDLET']=True
        self.g['ready']();self.level.is_in_play_in_editor.assert_not_called()
    def test_retired_lab_rejects_edits(self):
        self.editor_world.get_path_name.return_value='/Game/Wayfarer/Maps/KestrelLab.KestrelLab'
        with self.assertRaisesRegex(ValueError,'Open WayfarerPlay'):self.g['ready']()
    def test_unrelated_map_rejects_edits(self):
        self.editor_world.get_path_name.return_value='/Game/Other.Other'
        with self.assertRaisesRegex(ValueError,'Open WayfarerPlay'):self.g['ready']()
    def test_stop_play_restores_editor_validation(self):
        self.play=True;self.g['state']();self.play=False
        self.g['ready']();self.assertTrue(self.g['state']()['dirtyStateKnown'])

if __name__=='__main__':unittest.main(verbosity=2)
