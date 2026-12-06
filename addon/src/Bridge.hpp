#ifndef AC20BRIDGE_BRIDGE_HPP
#define AC20BRIDGE_BRIDGE_HPP

#include <string>

// Executes one JSON request line on Archicad's main thread and returns one
// JSON response line (without the trailing newline). Implemented in
// Commands.cpp; called only from the main-window message hook in Bridge.cpp.
std::string HandleRequest (const std::string& requestLine, const std::wstring& windowTitle);

#endif // AC20BRIDGE_BRIDGE_HPP
