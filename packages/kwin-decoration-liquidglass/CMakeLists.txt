cmake_minimum_required(VERSION 3.20)
project(kwin-decoration-liquidglass VERSION 2.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(ECM REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)
find_package(KF6 REQUIRED COMPONENTS CoreAddons ConfigWidgets I18n WindowSystem)
find_package(KDecoration3 REQUIRED)

add_library(kwin_liquidglass MODULE
    decoration.cpp
    button.cpp
)

target_link_libraries(kwin_liquidglass
    PRIVATE
        Qt6::Core
        Qt6::Gui
        Qt6::Widgets
        KF6::CoreAddons
        KF6::ConfigWidgets
        KF6::I18n
        KF6::WindowSystem
        KDecoration3::KDecoration
)

set_target_properties(kwin_liquidglass PROPERTIES OUTPUT_NAME "org.aeroos.liquidglass" PREFIX "")
install(TARGETS kwin_liquidglass DESTINATION /usr/lib/x86_64-linux-gnu/qt6/plugins/org.kde.kdecoration3)
