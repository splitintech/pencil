/*

Pencil2D - Traditional Animation Software
Copyright (C) 2005-2007 Patrick Corrieri & Pascal Naidon
Copyright (C) 2012-2020 Matthew Chiawen Chang

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License
as published by the Free Software Foundation; version 2 of the License.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

*/
#include "pencilsettings.h"

#include <QDir>
#include <QStandardPaths>
#include <QStringList>
#include <QDebug>
#ifdef STANLEE_AUTOMATION
#include <QCryptographicHash>
#include <QFileInfo>

QString pencilSettingsNamespace()
{
    static const QString name = [] {
        QString profile = qEnvironmentVariable("STANLEE_SETTINGS_DIR");
        if (profile.isEmpty()) { return QString("Pencil2D-Stanlee"); }
        QFileInfo info(profile);
        QString path = info.canonicalFilePath();
        if (path.isEmpty()) { path = info.absoluteFilePath(); }
        QByteArray identity = QCryptographicHash::hash(path.toUtf8(), QCryptographicHash::Sha256).toHex().left(24);
        return QString("Pencil2D-Stanlee-") + QString::fromLatin1(identity);
    }();
    return name;
}
#endif

namespace {
QString settingsProfile;
}

PencilSettings::PencilSettings()
    : QSettings(QSettings::defaultFormat(), QSettings::UserScope, PENCIL2D, PENCIL2D)
{
    if (format() == QSettings::IniFormat) { setFallbacksEnabled(false); }
}

void PencilSettings::useProfile(const QString& directory)
{
    if (directory.isEmpty()) { return; }
    settingsProfile = QDir(directory).absolutePath();
    QDir().mkpath(settingsProfile);
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat, QSettings::UserScope, settingsProfile);
}

QString PencilSettings::profileDirectory()
{
    return settingsProfile;
}

QString PencilSettings::dataDirectory()
{
    return settingsProfile.isEmpty() ? QStandardPaths::writableLocation(QStandardPaths::AppDataLocation)
                                     : QDir(settingsProfile).filePath("data");
}

// ==== Singleton ====

QSettings& pencilSettings()
{
    static PencilSettings settings;

    if ( !settings.contains("InitPencilSetting") )
    {
        restoreToDefaultSetting();
        settings.setValue("InitPencilSetting", true);
    }
    return settings;
}

void restoreToDefaultSetting() // TODO: finish reset list
{
    PencilSettings s;

    s.setValue(SETTING_AUTO_SAVE_NUMBER, 15);
    s.setValue(SETTING_TOOL_CURSOR, true);

    s.sync();
    qDebug("restored default tools");
}

void checkExistingShortcuts()
{
    QSettings defaultKey(":resources/kb.ini", QSettings::IniFormat);

    PencilSettings curSetting;
    foreach (QString pShortcutsKey, defaultKey.allKeys())
    {
        if ( ! curSetting.contains( pShortcutsKey ) )
        {
            curSetting.setValue(pShortcutsKey, defaultKey.value(pShortcutsKey));
        }
    }

    curSetting.beginGroup(SHORTCUTS_GROUP);
    defaultKey.beginGroup(SHORTCUTS_GROUP);
    foreach (QString pKey, curSetting.allKeys())
    {
        if ( !defaultKey.contains(pKey) )
        {
            curSetting.remove(pKey);
        }
    }
    defaultKey.endGroup();
    curSetting.endGroup();
    curSetting.sync();
}

void restoreShortcutsToDefault()
{
    QSettings defaultKey(":resources/kb.ini", QSettings::IniFormat);

    PencilSettings curSetting;
    curSetting.remove("shortcuts");

    foreach (QString pShortcutsKey, defaultKey.allKeys())
    {
        curSetting.setValue(pShortcutsKey, defaultKey.value(pShortcutsKey));
    }
}
