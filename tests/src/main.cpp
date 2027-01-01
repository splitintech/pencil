/*

Pencil2D - Traditional Animation Software
Copyright (C) 2012-2020 Matthew Chiawen Chang

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License
as published by the Free Software Foundation; version 2 of the License.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

*/

#define CATCH_CONFIG_RUNNER
#include "catch.hpp"

#include <QApplication>
#include <QTemporaryDir>
#include "pencilsettings.h"

int main(int argc, char* argv[])
{
    QTemporaryDir profile;
    if (!profile.isValid()) { return 1; }
#ifdef STANLEE_AUTOMATION
    qputenv("STANLEE_SETTINGS_DIR", profile.path().toUtf8());
#endif
    PencilSettings::useProfile(profile.path());
    QApplication a(argc, argv);
    const int result = Catch::Session().run(argc, argv);
    pencilSettings().sync();
    return result;
}
