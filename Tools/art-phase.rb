# Both the checked-in project and project generator use this same resource policy.
def configure_dotling_art(target)
  target.resources_build_phase.files.to_a.each do |build_file|
    build_file.remove_from_project if build_file.file_ref&.path&.start_with?('Resources/')
  end
  phase = target.shell_script_build_phases.find { |p| p.name == 'Stage Dotling artwork' }
  phase ||= target.new_shell_script_build_phase('Stage Dotling artwork')
  phase.shell_script = 'set -eu
/usr/bin/python3 "$SRCROOT/Tools/package-art.py" "$TARGET_NAME" "$TARGET_BUILD_DIR/$UNLOCALIZED_RESOURCES_FOLDER_PATH"'
  phase.always_out_of_date = '1'
  target.build_configurations.each { |c| c.build_settings['ENABLE_USER_SCRIPT_SANDBOXING'] = 'NO' }
end
