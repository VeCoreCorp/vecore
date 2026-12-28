Name:           vecore
Version:        0.1.0
Release:        0.1.alpha%{?dist}
Summary:        Dark-green desktop mode tweaker for GNOME and KDE Plasma (Wayland)

License:        GPL-3.0-only
URL:            https://github.com/godgul123123-bit/vecore
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       python3
Requires:       python3-pyside6
Requires:       qt6-qtdeclarative
Recommends:     gsettings-desktop-schemas
Recommends:     gnome-shell
Recommends:     gnome-extensions-app
Recommends:     power-profiles-daemon
Recommends:     pipewire
Recommends:     wireplumber
Suggests:       tuned
Suggests:       tlp

%description
VECORE is a user-space desktop tweaker for GNOME and KDE Plasma on Wayland.
It switches between Normal / Games / Quiet / Streaming presets, offers a local
deterministic audit with rules/*.json, a background autopilot with hysteresis,
safe theme and extension libraries with sha256 checks, rice packs (*.vecore.json)
and snapshots with full rollback. No sudo required for base features.

%prep
%autosetup -n vecore-%{version}

%build
# Pure Python + QML; nothing to compile.

%install
install -d %{buildroot}%{_bindir}
install -d %{buildroot}%{_datadir}/vecore
install -d %{buildroot}%{_datadir}/applications
install -d %{buildroot}%{_datadir}/icons/hicolor/scalable/apps

cp -a vecore.py core tweaks ui rules catalog assets packs %{buildroot}%{_datadir}/vecore/
cat > %{buildroot}%{_bindir}/vecore <<'EOF'
#!/bin/sh
exec python3 /usr/share/vecore/vecore.py "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/vecore
install -m 644 packaging/local.vecore.desktop %{buildroot}%{_datadir}/applications/local.vecore.desktop
install -m 644 assets/vecore.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/local.vecore.svg

%files
%{_bindir}/vecore
%dir %{_datadir}/vecore
%{_datadir}/vecore/vecore.py
%{_datadir}/vecore/core
%{_datadir}/vecore/tweaks
%{_datadir}/vecore/ui
%{_datadir}/vecore/rules
%{_datadir}/vecore/catalog
%{_datadir}/vecore/assets
%{_datadir}/vecore/packs
%{_datadir}/applications/local.vecore.desktop
%{_datadir}/icons/hicolor/scalable/apps/local.vecore.svg

%changelog
* Mon Dec 28 2026 VECORE contributors <vecore@example.invalid> - 0.1.0-0.1.alpha
- Initial v0.1.0-alpha packaging for Fedora COPR / Nobara
