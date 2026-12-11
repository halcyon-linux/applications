# Vendor RPM rewrap (openchamber/openchamber releases).
# The desktop client ships its own Electron runtime under /opt/OpenChamber.
# The vendor payload carries build-id links (dropped) and its self-updater
# config (removed so dnf and the in-app updater do not fight). Upstream's
# 2.5.2 RPM stopped shipping an AppStream metainfo, so this package carries
# its own (Source2).
# Sources are fetched by mock at SRPM-build time; nothing is downloaded in %prep.
%define debug_package %{nil}
%global _build_id_links none

Name:           openchamber
Version:        2.10.0
Release:        1%{?dist}
Summary:        Agentic Development Environment based on OpenCode AI agent
License:        MIT
URL:            https://openchamber.dev/
Source0:        https://github.com/openchamber/openchamber/releases/download/v%{version}/OpenChamber-%{version}-linux-x86_64.rpm
Source1:        https://raw.githubusercontent.com/openchamber/openchamber/v%{version}/LICENSE
Source2:        openchamber.metainfo.xml

ExclusiveArch:  x86_64

BuildRequires:  appstream
BuildRequires:  cpio
BuildRequires:  desktop-file-utils

# The vendor payload bundles its own sonames under /opt/OpenChamber
# (libffmpeg.so, libvulkan.so.1, libvk_swiftshader.so and the sherpa-onnx /
# onnxruntime pair), so suppress Provides from that directory — nothing
# outside the bundle may resolve against them — and exclude the matching
# Requires: the bundled libonnxruntime carries no VERS_1.28.2 symbol
# version, so that require is unsatisfiable even self-referentially and
# failed repoclosure on 2.5.2-3 (observed 2026-10-26).
%global __provides_exclude_from ^/opt/OpenChamber/
%global __requires_exclude ^libonnxruntime[.]so|^libsherpa-onnx-c-api[.]so|^libffmpeg[.]so

# Electron runtime deps — the automatic ELF deps cover linked sonames
# (gtk3, nss, atk, ...); these are the ones the binary only dlopen()s,
# plus the desktop bits — the same set opencode-desktop declares.
Requires:       gtk3
Requires:       nss
Requires:       at-spi2-core
Requires:       libXScrnSaver
Requires:       libXtst
Requires:       libnotify
Requires:       xdg-utils
Requires:       ripgrep

%description
OpenChamber is an agentic development environment based on the OpenCode AI
agent. This package rewraps the upstream prebuilt Linux RPM for Fedora.

%prep
rpm2cpio %{SOURCE0} | cpio -idmu

%build
# Nothing to compile: the prebuilt Electron app is unpacked in prep.

%install
cp -a opt %{buildroot}/
cp -a usr %{buildroot}/
# the vendor RPM was built with build-id links; nothing packages them
rm -rf %{buildroot}/usr/lib/.build-id
# the in-app updater would fight dnf
rm -f %{buildroot}/opt/OpenChamber/resources/app-update.yml
install -Dpm0644 %{SOURCE1} %{buildroot}%{_licensedir}/%{name}/LICENSE
install -Dpm0644 %{SOURCE2} %{buildroot}%{_metainfodir}/openchamber.metainfo.xml
# The vendor payload carries node-native modules with upstream's own
# build-machine RPATHs — sherpa-onnx.node ships an absolute runpath into
# the upstream CI workspace plus an empty entry. check-rpaths hard-fails
# exactly those two classes; allow them and keep the check for the rest.
export QA_RPATHS=$(( 0x0002 | 0x0010 ))

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/openchamber.metainfo.xml

%files
/opt/OpenChamber/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png
%{_metainfodir}/openchamber.metainfo.xml
%license %{_licensedir}/%{name}/LICENSE

%changelog
* Wed Nov 04 2026 halcyon-linux <aahsnr041@proton.me> - 2.6.1-1
- Update to OpenChamber 2.6.1 (from ok8219/OpenChamber Copr)

* Tue Oct 27 2026 halcyon-linux <aahsnr041@proton.me> - 2.5.2-5
- Escape the __requires_exclude regex with brackets: rpm strips backslashes while
  expanding the macro, leaving a loose pattern (the bug that silently disabled
  chatgpt-desktop's exclusion)

* Mon Oct 26 2026 halcyon-autoupdate <aahsnr041@proton.me> - 2.5.2-4
- Make the bundled sonames private: suppress Provides from /opt/OpenChamber
  and exclude the matching Requires — the bundled libonnxruntime has no
  VERS_1.28.2 symbol version, and that unresolved dep failed repoclosure on
  -3

* Mon Oct 26 2026 halcyon-autoupdate <aahsnr041@proton.me> - 2.5.2-3
- Ship our own AppStream metainfo: upstream's 2.5.2 RPM dropped the file
  the glob claimed, failing %files after the RPATH fix had cleared the brp
  stage

* Mon Oct 26 2026 halcyon-autoupdate <aahsnr041@proton.me> - 2.5.2-2
- Allow the vendor payload's upstream-CI RPATH classes through check-rpaths
  (QA_RPATHS 0x0002|0x0010): sherpa-onnx.node ships both, and the hook
  hard-failed every openchamber build so far

* Fri Oct 23 2026 halcyon-autobuild - 2.5.0-1
- Initial packaging (vendor-RPM rewrap per the opencode-desktop pattern)