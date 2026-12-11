# Keep the mobile texture-reference extension reproducible without changing the shared dependency pin.
if(ANDROID OR SOH_APPLE_MOBILE)
    find_package(Git REQUIRED)
    set(texture_reference_patch "${CMAKE_CURRENT_LIST_DIR}/patches/libultraship-texture-references.patch")
    set(texture_reference_root "${CMAKE_SOURCE_DIR}/libultraship")
    execute_process(COMMAND "${GIT_EXECUTABLE}" apply --reverse --check "${texture_reference_patch}"
        WORKING_DIRECTORY "${texture_reference_root}" RESULT_VARIABLE texture_reference_applied
        OUTPUT_QUIET ERROR_QUIET)
    if(NOT texture_reference_applied EQUAL 0)
        execute_process(COMMAND "${GIT_EXECUTABLE}" apply --check "${texture_reference_patch}"
            WORKING_DIRECTORY "${texture_reference_root}" RESULT_VARIABLE texture_reference_clean
            OUTPUT_QUIET ERROR_QUIET)
        if(NOT texture_reference_clean EQUAL 0)
            message(FATAL_ERROR "Texture reference patch does not match libultraship; preserve local changes and review the dependency.")
        endif()
        execute_process(COMMAND "${GIT_EXECUTABLE}" apply "${texture_reference_patch}"
            WORKING_DIRECTORY "${texture_reference_root}" RESULT_VARIABLE texture_reference_result)
        if(NOT texture_reference_result EQUAL 0)
            message(FATAL_ERROR "Could not apply texture reference support")
        endif()
    endif()
endif()
