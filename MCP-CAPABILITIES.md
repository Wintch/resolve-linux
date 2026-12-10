# davinci-resolve-mcp capability map

Not the vendor's README repeated: extracted from the running code
(`src/server.py`) via `mcp.list_tools()` + docstring parsing. The vendor
README's tool-level number counts something else (granular mode exposes
roughly one MCP tool per API method); this counts the compound server's
internal `action=` values. See [README.md](README.md#scripting-api-and-mcp)
for the setup and
[pipelines/mcp-benchmark/README.md](pipelines/mcp-benchmark/README.md) for
the live tests run against this catalog; this file is just the map.

## Version

Community server **v5.14.38** (regression suite, [UPGRADE-21.2.1.md](UPGRADE-21.2.1.md)): 37 tools, 753 documented actions; the vendor server of Resolve 21.2.1 has 19 tools (`get_scripting_docs` is now `get_docs`, `describe_timeline` is new). The text and table below were not re-extracted: they describe up to **v5.2.11**: 37 tools. The action table below was extracted
at v4.13.2 (721 actions; the absolute count depends on the parser, because
each tool documents its actions in a different format, so compare deltas, not
totals). Added since and not in the table: `timeline.replace_source_range`
(slip a clip to a new source range: re-places it with its grade/transform,
destructive, `dry_run` supported) and `timeline_item.probe_keyframe_override`
(v4.15.0). v4.16.0 added no action but cross-cutting parameters: `timeline_id`
/ `timeline_name` pinning on every timeline-scoped tool, `ignored_params` on
success, `timeline_item_id` on the `timeline_item*` tools, `make_current` on
`timeline duplicate`, `target: "timeline"` on `drx generate`, and MCP
`isError: true` on every error envelope. Later releases, also outside the table: power windows
for Resolve 21 (v4.17), caption editing with Resolve open (v4.18), offline writers for speed
ramps, keyframed grades and Magic Mask clicks (v4.19), a `source` (`auto`/`shipped`/`installed`)
on `search_api` / `describe_api` / `api_surface` so they read the installed Resolve's own stub
(v5.1), and the film-scoring handoff: `timeline_markers export_cue_sheet`,
`compare_cue_sheets`, `timeline film_snapshot` / `film_stems_return` / `film_preflight` (v5.2).
v5.2.9 tightened argument handling: an argument passed beside `action` instead of inside `params`
is refused with `UNKNOWN_ARGUMENTS` (it used to be dropped), and a `clip_infos` `track_index` that
names no existing track is refused (`INVALID_TRACK_INDEX` / `TRACK_INDEX_OUT_OF_RANGE`) instead of
landing on track 1. v5.2.4 fixed `probe_interchange_roundtrip` leaving another timeline current.
v5.0 removed spec hooks from `project_manager apply_spec` and caller-chosen binaries from the
advanced server. `script_plugin` no longer has
`execute` / `run_inline` (removed upstream in v3.0.0: the server does not run
caller-supplied code).

## Full tool → action catalog

| Tool | Actions | Names |
|---|---|---|
| `setup` | 4 | `schema`, `get_defaults`, `set_defaults`, `clear_defaults` |
| `resolve_control` | 48 | `is_studio`, `get_keyboard_presets`, `get_current_keyboard_preset`, `launch`, `runtime_mode`, `get_version`, `mcp_update_status`, `set_mcp_update_policy`, `ignore_mcp_update`, `snooze_mcp_update`, `clear_mcp_update_preferences`, `api_truth`, `check_version_support`, `verification_stats`, `report_issue`, `job_status`, `list_jobs`, `get_page`, `open_page`, `get_keyframe_mode`, `set_keyframe_mode`, `quit`, `get_fairlight_presets`, `search_api`, `describe_api`, `api_surface`, `set_high_priority`, `disable_background_tasks_for_current_session`, `list_user_preferences_presets`, `save_user_preferences_preset`, `load_user_preferences_preset`, `delete_user_preferences_preset`, `import_user_preferences_preset`, `export_user_preferences_preset`, `open_control_panel`, `control_panel_status`, `close_control_panel`, `save_state`, `restore_state`, `get_execution_trace`, `get_execution`, `list_recent_executions`, `begin_execution`, `end_execution`, `export_execution_report`, `clear_executions`, `inspect_operation`, `list_lifecycle_hooks` |
| `layout_presets` | 7 | `list`, `save`, `load`, `update`, `export`, `import_preset`, `delete` |
| `render_presets` | 6 | `import_render`, `export_render`, `import_burnin`, `export_burnin`, `list_burnin`, `delete_burnin` |
| `project_manager` | 32 | `list`, `list_attributes`, `get_current`, `snapshot`, `create`, `load`, `save`, `close`, `delete`, `import_project`, `export_project`, `archive`, `restore`, `project_capabilities`, `probe_project_lifecycle`, `probe_project_settings`, `safe_project_create`, `safe_project_export`, `safe_project_import`, `safe_project_archive`, `safe_project_restore`, `safe_project_delete`, `safe_set_project_settings`, `project_settings_snapshot`, `database_capabilities`, `safe_set_current_database`, `preset_lifecycle_probe`, `project_boundary_report`, `lint`, `diff_to_spec`, `plan_spec`, `apply_spec` |
| `project_manager_folders` | 7 | `list`, `get_current`, `create`, `delete`, `open`, `goto_root`, `goto_parent` |
| `project_manager_cloud` | 4 | `create`, `load`, `import_project`, `restore` |
| `project_manager_database` | 3 | `get_current`, `list`, `set_current` |
| `project_settings` | 20 | `get_project_settings_presets`, `get_name`, `set_name`, `get_setting`, `set_setting`, `get_unique_id`, `get_presets`, `set_preset`, `refresh_luts`, `get_gallery`, `export_frame_as_still`, `project_summary`, `load_burnin_preset`, `insert_audio`, `get_color_groups`, `add_color_group`, `delete_color_group`, `apply_fairlight_preset`, `generate_speech`, `reset_intellisearch_analysis` |
| `render` | 39 | `get_audio_formats`, `get_audio_codecs`, `add_job`, `delete_job`, `delete_all_jobs`, `list_jobs`, `get_job_status`, `verify_output`, `start`, `stop`, `is_rendering`, `get_formats`, `get_codecs`, `get_format_and_codec`, `set_format_and_codec`, `get_mode`, `set_mode`, `get_resolutions`, `get_settings`, `set_settings`, `list_presets`, `load_preset`, `save_preset`, `delete_preset`, `quick_export_presets`, `quick_export`, `render_capabilities`, `probe_render_matrix`, `probe_render_settings`, `validate_render_settings`, `safe_set_render_settings`, `prepare_render_job`, `render_job_lifecycle_probe`, `quick_export_capabilities`, `safe_quick_export`, `export_render_boundary_report`, `list_delivery_targets`, `resolve_delivery_target`, `prepare_delivery_job` |
| `media_storage` | 7 | `get_volumes`, `get_subfolders`, `get_files`, `reveal`, `import_to_pool`, `add_clip_mattes`, `add_timeline_mattes` |
| `media_pool` | 51 | `create_multicam_clip`, `get_root_folder`, `get_current_folder`, `set_current_folder`, `add_subfolder`, `delete_folders`, `move_folders`, `refresh`, `create_timeline`, `create_timeline_from_clips`, `setup_multicam_timeline`, `import_timeline`, `delete_timelines`, `append_to_timeline`, `import_media`, `import_bounded_media`, `delete_clips`, `move_clips`, `relink`, `unlink`, `export_metadata`, `get_unique_id`, `create_stereo_clip`, `auto_sync_audio`, `get_selected`, `set_selected`, `get_clip_mattes`, `get_timeline_mattes`, `delete_clip_mattes`, `import_folder`, `ingest_capabilities`, `probe_media_pool`, `probe_ingest_item`, `safe_import_media`, `safe_import_sequence`, `safe_import_folder`, `organize_clips`, `copy_metadata`, `normalize_metadata`, `probe_clip_properties`, `metadata_field_inventory`, `safe_relink`, `safe_unlink`, `check_proxy_media_compatibility`, `link_proxy_checked`, `link_full_resolution_checked`, `capture_media_template`, `set_clip_marks`, `clear_clip_marks`, `copy_clip_annotations`, `media_pool_boundary_report` |
| `folder` | 13 | `get_clips`, `get_name`, `get_subfolders`, `is_stale`, `get_unique_id`, `export`, `transcribe_audio`, `clear_transcription`, `perform_audio_classification`, `clear_audio_classification`, `analyze_for_intellisearch`, `analyze_for_slate`, `remove_motion_blur` |
| `media_pool_item` | 34 | `get_name`, `get_metadata`, `set_metadata`, `get_third_party_metadata`, `set_third_party_metadata`, `get_media_id`, `get_clip_property`, `set_clip_property`, `get_clip_color`, `set_clip_color`, `clear_clip_color`, `link_proxy`, `unlink_proxy`, `replace_clip`, `set_name`, `link_full_resolution_media`, `monitor_growing_file`, `replace_clip_preserve_sub_clip`, `get_unique_id`, `transcribe_audio`, `clear_transcription`, `get_transcription`, `extract_frames`, `perform_audio_classification`, `clear_audio_classification`, `analyze_for_intellisearch`, `analyze_for_slate`, `remove_motion_blur`, `get_audio_mapping`, `get_mark_in_out`, `set_mark_in_out`, `clear_mark_in_out`, `get_timeline`, `open_in_viewer` |
| `media_pool_item_markers` | 15 | `add`, `get_all`, `get_by_custom_data`, `update_custom_data`, `get_custom_data`, `delete_by_color`, `delete_at_frame`, `delete_by_custom_data`, `add_flag`, `get_flags`, `clear_flags`, `set_name`, `link_full_resolution_media`, `monitor_growing_file`, `replace_clip_preserve_sub_clip` |
| `media_analysis` | 43 | `capabilities`, `install_guidance`, `get_caps`, `set_caps_preset`, `get_usage`, `get_resolve_ai_usage`, `get_ai_governance`, `set_ai_governance`, `resolve_output_root`, `plan`, `analyze_file`, `analyze_clip`, `analyze_bin`, `analyze_project`, `analyze_sequence`, `analyze_timeline`, `detect_sync_events`, `add_sync_event_markers`, `publish_clip_metadata`, `commit_vision`, `review_timeline_markers`, `summarize`, `get_report`, `build_index`, `index_status`, `query_index`, `start_batch_job`, `run_batch_job_slice`, `batch_job_status`, `list_batch_jobs`, `cancel_batch_job`, `resume_batch_job`, `cleanup_artifacts`, `strata_status`, `backfill_words`, `strata_run`, `take_diff`, `cut_candidates`, `strata_query`, `timeline_strata`, `plan_story_beats`, `commit_story_beats`, `list_story_beats` |
| `timeline_versioning` | 10 | `begin_run`, `end_run`, `list_runs`, `archive_current`, `list_versions`, `diff_timelines`, `get_history`, `rollback`, `prune`, `registry` |
| `edit_engine` | 10 | `plan_selects`, `execute_selects`, `plan_tighten`, `execute_tighten`, `plan_silence_ripple`, `execute_silence_ripple`, `plan_swap`, `execute_swap`, `list_plans`, `get_plan` |
| `timeline` | 95 | `set_output_blanking`, `normalize_audio_level`, `auto_align_clips`, `get_normalize_audio_modes`, `get_output_blanking`, `list`, `get_current`, `set_current`, `get_name`, `set_name`, `get_start_frame`, `get_end_frame`, `get_start_timecode`, `set_start_timecode`, `get_track_count`, `add_track`, `delete_track`, `get_track_sub_type`, `set_track_enable`, `get_track_enabled`, `set_track_lock`, `get_track_locked`, `get_track_name`, `set_track_name`, `get_items`, `clip_where`, `delete_clips`, `set_clips_linked`, `duplicate`, `duplicate_clips`, `copy_clips`, `move_clips`, `ripple_insert`, `overwrite_range`, `lift_range`, `story_spine_report`, `create_variant_from_ranges`, `bulk_set_item_properties`, `apply_look_to_items`, `thumbnail_contact_sheet`, `marker_thumbnail_review`, `edit_kernel_capabilities`, `probe_edit_kernel_item`, `title_property_scan`, `set_title_text`, `bulk_set_title_text`, `create_compound_clip`, `create_fusion_clip`, `import_into_timeline`, `export`, `get_setting`, `set_setting`, `insert_generator`, `insert_fusion_generator`, `insert_fusion_composition`, `insert_ofx_generator`, `insert_title`, `insert_fusion_title`, `get_unique_id`, `get_node_graph`, `get_media_pool_item`, `get_transcript`, `propose_cuts`, `apply_cuts`, `get_mark_in_out`, `set_mark_in_out`, `clear_mark_in_out`, `convert_to_stereo`, `get_items_in_track`, `get_voice_isolation_state`, `set_voice_isolation_state`, `extract_source_frame_ranges`, `conform_capabilities`, `probe_timeline_structure`, `detect_gaps_overlaps`, `source_range_report`, `export_timeline_checked`, `import_timeline_checked`, `import_from_drp`, `compare_timelines`, `probe_interchange_roundtrip`, `detect_missing_media`, `build_relink_plan`, `conform_boundary_report`, `audio_capabilities`, `probe_audio_item`, `probe_audio_track`, `safe_set_audio_properties`, `audio_mix_capability_report`, `voice_isolation_capabilities`, `audio_mapping_report`, `safe_auto_sync_audio`, `transcription_capabilities`, `subtitle_generation_probe`, `fairlight_boundary_report` |
| `timeline_markers` | 22 | `add`, `get_all`, `get_by_custom_data`, `update_custom_data`, `get_custom_data`, `delete_by_color`, `delete_at_frame`, `delete_by_custom_data`, `get_current_timecode`, `set_current_timecode`, `get_current_video_item`, `get_thumbnail`, `get_thumbnail_image`, `annotation_capabilities`, `probe_annotations`, `normalize_marker_payload`, `copy_annotations`, `move_annotations`, `sync_marker_custom_data`, `clear_annotations_by_scope`, `export_review_report`, `annotation_boundary_report` |
| `timeline_frame` | 2 | `capture`, `capabilities` |
| `timeline_ai` | 7 | `create_subtitles`, `detect_scene_cuts`, `analyze_dolby_vision`, `grab_still`, `grab_all_stills`, `list_title_presets`, `set_subtitle_preset` |
| `timeline_item` | 53 | `flatten_multicam`, `set_output_blanking`, `set_use_timeline_for_output_blanking`, `add_transition`, `set_speed`, `set_fades`, `get_speed`, `get_fades`, `get_type`, `get_output_blanking`, `get_use_timeline_for_output_blanking`, `get_name`, `get_property`, `set_property`, `get_duration`, `get_start`, `get_end`, `get_source_start_frame`, `get_source_end_frame`, `get_source_start_time`, `get_source_end_time`, `get_left_offset`, `get_right_offset`, `set_clip_enabled`, `get_clip_enabled`, `update_sidecar`, `get_unique_id`, `get_media_pool_item`, `get_stereo_convergence`, `get_stereo_left_window`, `get_stereo_right_window`, `get_linked_items`, `get_track_type_and_index`, `get_source_audio_mapping`, `load_burnin_preset`, `set_name`, `get_voice_isolation_state`, `set_voice_isolation_state`, `get_retime`, `set_retime`, `get_transform`, `set_transform`, `get_crop`, `set_crop`, `get_composite`, `set_composite`, `get_audio`, `set_audio`, `get_keyframes`, `add_keyframe`, `modify_keyframe`, `delete_keyframe`, `set_keyframe_interpolation` |
| `timeline_item_markers` | 14 | `add`, `get_all`, `get_by_custom_data`, `update_custom_data`, `get_custom_data`, `delete_by_color`, `delete_at_frame`, `delete_by_custom_data`, `add_flag`, `get_flags`, `clear_flags`, `get_clip_color`, `set_clip_color`, `clear_clip_color` |
| `timeline_item_fusion` | 12 | `add_comp`, `get_comp_count`, `get_comp_names`, `get_comp_by_name`, `get_comp_by_index`, `export_comp`, `import_comp`, `delete_comp`, `load_comp`, `rename_comp`, `get_cache_enabled`, `set_cache` |
| `timeline_item_color` | 36 | `grade_evidence_base`, `grade_capabilities`, `probe_grade_item`, `probe_node_graph`, `grade_version_snapshot`, `color_group_capabilities`, `gallery_capabilities`, `grade_boundary_report`, `get_current_version`, `get_version_names`, `get_node_graph`, `get_color_group`, `get_color_cache`, `get_fusion_cache`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`, `grade_version_restore`, `set_cdl`, `copy_grades`, `export_lut`, `reset_all_node_colors`, `add_version`, `load_version`, `rename_version`, `delete_version`, `assign_color_group`, `remove_from_color_group`, `set_color_cache`, `set_fusion_cache`, `stabilize`, `smart_reframe`, `create_magic_mask`, `regenerate_magic_mask` |
| `timeline_item_takes` | 7 | `add`, `get_count`, `get_selected_index`, `get_by_index`, `select`, `delete`, `finalize` |
| `gallery` | 8 | `get_album_name`, `set_album_name`, `get_current_album`, `set_current_album`, `get_still_albums`, `get_power_grade_albums`, `create_still_album`, `create_power_grade_album` |
| `gallery_stills` | 7 | `get_stills`, `get_label`, `set_label`, `import_stills`, `export_stills`, `grab_and_export`, `delete_stills` |
| `graph` | 11 | `get_num_nodes`, `get_lut`, `get_node_cache`, `get_node_label`, `get_tools_in_node`, `set_lut`, `set_node_cache`, `set_node_enabled`, `apply_grade_from_drx`, `apply_arri_cdl_lut`, `reset_all_grades` |
| `color_group` | 6 | `list`, `get_name`, `set_name`, `get_clips`, `get_pre_clip_graph`, `get_post_clip_graph` |
| `fusion_comp` | 42 | `add_tool`, `delete_tool`, `get_tool_list`, `find_tool`, `connect`, `disconnect`, `get_inputs`, `get_outputs`, `set_input`, `get_input`, `set_attrs`, `get_attrs`, `add_keyframe`, `add_modifier`, `get_keyframes`, `delete_keyframe`, `get_comp_info`, `get_position`, `set_position`, `copy_tool`, `auto_arrange`, `set_frame_range`, `get_frame_range`, `render`, `start_undo`, `end_undo`, `bulk_set_inputs`, `bulk_set_expressions`, `group_settings_export`, `group_settings_splice_inputs`, `group_settings_load`, `probe_group_published_inputs`, `fusion_graph_capabilities`, `probe_fusion_comp`, `probe_fusion_tool`, `safe_add_tool`, `safe_set_inputs`, `safe_connect_tools`, `fusion_boundary_report`, `add_fusion_mask`, `set_text_plus`, `get_text_plus` |
| `fuse_plugin` | 8 | `path`, `list`, `install`, `remove`, `read`, `validate`, `template`, `list_templates` |
| `dctl` | 10 | `path`, `list`, `install`, `remove`, `read`, `encrypt_native`, `validate`, `validate_native`, `template`, `list_templates` |
| `lut` | 7 | `path`, `list`, `read`, `install`, `remove`, `attenuate`, `capabilities` |
| `script_plugin` | 17 | `path`, `categories`, `list`, `install`, `remove`, `read`, `validate`, `template`, `list_templates`, `extension_capabilities`, `probe_fuse_lifecycle`, `probe_dctl_lifecycle`, `probe_script_lifecycle`, `safe_install_extension`, `safe_remove_extension`, `refresh_or_restart_required`, `extension_boundary_report` |
| `knowledge` | 4 | `topics`, `get`, `search`, `capabilities` |

## The vendor's own server (`/opt/resolve/bin/ResolveMCP`)

Shipped with Resolve Studio 21.1+; `ResolveMCP --dump-tools` prints the catalog. On 21.2, 18 tools, no
`action=` layer: `launch_resolve`, `get_resolve_status`, `get_whats_new`, `get_scripting_api` (the 21.2 stubs),
`search_scripting_api`, `get_scripting_docs` (documentation), `run_script` (Python 3.14 in a sandbox that blocks
filesystem, network and process access; `resolve` and `project` are pre-injected; `print` and `result` are returned),
**`run_script_unsafe`** (the same with full system access: a shell), `list_luts`, `read_dctl`, `write_dctl`,
`delete_lut_file` (a file name in the MCP LUT directory `~/.local/share/DaVinciResolve/LUT/MCP`, `.cube` or `.dctl`),
`generate_lut`, `list_extras_packages`, `install_extras_package`, `describe_grade` (per-node tools, labels, enabled state,
CDL equivalent and color management; sources `timeline_item`, `timeline`, `photo`), `get_image` (a rendered, graded frame;
sources `timeline`, `timeline_item`, `media_pool_clip`, `photo`; JPEG downscaled to 1024 px unless `max_dimension` is
given; works under `-nogui`; the same frame gives identical bytes) and `get_thumbnails` (a grid image of several frames;
the playhead never moves). 21.1.1 shipped 14: `delete_lut_file` was `delete_lut` (same argument), its `list_dctls`,
`update_dctl` and `delete_dctl` are not in the 21.2 catalog, and `read_dctl`, `write_dctl`, the extras, `describe_grade`,
`get_image` and `get_thumbnails` did not exist. The community server above has 37 tools and about 720 typed actions and no
caller-supplied code. They can run against the same Resolve at the same time; behind a restricted SSH key hide
`run_script_unsafe` (`pipelines/mcp-benchmark/mcp_filter.py`).
