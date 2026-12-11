# The application version is shared by Android, iOS and tvOS.
file(READ "${CMAKE_SOURCE_DIR}/port-version.json" unbound_port_version_json)
string(JSON UNBOUND_PORT_VERSION GET "${unbound_port_version_json}" version)
string(JSON UNBOUND_PORT_BUILD_NUMBER GET "${unbound_port_version_json}" build_number)
string(JSON UNBOUND_PORT_CHANNEL GET "${unbound_port_version_json}" channel)
if(NOT UNBOUND_PORT_VERSION MATCHES "^[0-9]+\\.[0-9]+\\.[0-9]+$" OR
   NOT UNBOUND_PORT_BUILD_NUMBER MATCHES "^[1-9][0-9]*$")
    message(FATAL_ERROR "Invalid shared port version")
endif()
set(SOH_IOS_VERSION "${UNBOUND_PORT_VERSION}")
set(SOH_IOS_BUILD_NUMBER "${UNBOUND_PORT_BUILD_NUMBER}")
