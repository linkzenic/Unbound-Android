if(ANDROID OR CMAKE_SYSTEM_NAME MATCHES "iOS|tvOS")
# Local release configuration; keep file, macro and debug paths generic.
set(unbound_public_maps "$ENV{HOME}=/build-user" "${CMAKE_SOURCE_DIR}=." "${CMAKE_BINARY_DIR}=./build")
get_cmake_property(unbound_all_variables VARIABLES)
foreach(variable IN LISTS unbound_all_variables)
    if(variable MATCHES "^FETCHCONTENT_SOURCE_DIR_" AND IS_DIRECTORY "${${variable}}")
        list(APPEND unbound_public_maps "${${variable}}=./dependencies/${variable}")
    endif()
endforeach()
foreach(mapping IN LISTS unbound_public_maps)
    add_compile_options("-ffile-prefix-map=${mapping}" "-fmacro-prefix-map=${mapping}" "-fdebug-prefix-map=${mapping}")
endforeach()

endif()
