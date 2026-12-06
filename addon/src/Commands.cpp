// *****************************************************************************
// Command implementations for the AC20 bridge.
//
// Every function in this file runs on Archicad's main thread, called from the
// main-window message hook in Bridge.cpp. Modifications are wrapped in
// ACAPI_CallUndoableCommand so they land in the project's undo queue like any
// other user action.
// *****************************************************************************

#include "APIEnvir.h"
#include "ACAPinc.h"

#include "Bridge.hpp"
#include "Json.hpp"

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <string>

namespace json = ac20json;

#define AC20BRIDGE_VERSION "1.0.0"
#define AC20BRIDGE_PORT    19720

// ---------------------------------------------------------------- conversions

static std::string U2U8 (const GS::UniString& value)
{
	const int length = static_cast<int> (value.GetLength ());
	if (length <= 0)
		return std::string ();

	// ToUStr() is stable across the AC20-era GSRoot versions; ToCStr()'s
	// from/range overload is newer. Copy the UTF-16 buffer while the UStr
	// temporary is still alive, then convert it with Win32.
	const std::wstring wide (reinterpret_cast<const wchar_t*> (value.ToUStr ().Get ()),
							 static_cast<std::size_t> (length));

	const int needed = ::WideCharToMultiByte (CP_UTF8, 0, wide.c_str (), length,
											  nullptr, 0, nullptr, nullptr);
	if (needed <= 0)
		return std::string ();

	std::string result (static_cast<std::size_t> (needed), '\0');
	::WideCharToMultiByte (CP_UTF8, 0, wide.c_str (), length,
						   &result[0], needed, nullptr, nullptr);
	return result;
}

static GS::UniString U8 (const std::string& value)
{
	return GS::UniString (value.c_str (), CC_UTF8);
}

static std::string W2U8 (const std::wstring& value)
{
	if (value.empty ())
		return std::string ();

	const int needed = ::WideCharToMultiByte (CP_UTF8, 0, value.c_str (),
											  static_cast<int> (value.size ()),
											  nullptr, 0, nullptr, nullptr);
	if (needed <= 0)
		return std::string ();

	std::string result (static_cast<std::size_t> (needed), '\0');
	::WideCharToMultiByte (CP_UTF8, 0, value.c_str (),
						   static_cast<int> (value.size ()),
						   &result[0], needed, nullptr, nullptr);
	return result;
}

static std::string Trim (const std::string& value)
{
	std::size_t begin = 0;
	std::size_t end = value.size ();
	while (begin < end && (value[begin] == ' ' || value[begin] == '\t' || value[begin] == '\r' || value[begin] == '\n'))
		++begin;
	while (end > begin && (value[end - 1] == ' ' || value[end - 1] == '\t' || value[end - 1] == '\r' || value[end - 1] == '\n'))
		--end;
	return value.substr (begin, end - begin);
}

static std::string Lower (const std::string& value)
{
	std::string result = value;
	for (std::size_t i = 0; i < result.size (); ++i) {
		if (result[i] >= 'A' && result[i] <= 'Z')
			result[i] = static_cast<char> (result[i] - 'A' + 'a');
	}
	return result;
}

static std::string ProjectNameFromTitle (const std::string& title)
{
	const char* separators[] = {
		" - GRAPHISOFT", " - Graphisoft", " - ARCHICAD", " - Archicad"
	};
	for (std::size_t i = 0; i < sizeof (separators) / sizeof (separators[0]); ++i) {
		const std::string::size_type pos = title.find (separators[i]);
		if (pos != std::string::npos)
			return Trim (title.substr (0, pos));
	}
	return Trim (title);
}

// ---------------------------------------------------------------- response helpers

static json::Json Ok (const json::Json& request, const json::Json& result)
{
	json::Json response = json::Json::MakeObject ();
	response["id"] = request["id"];
	response["ok"] = true;
	response["result"] = result;
	return response;
}

static json::Json Err (const json::Json& request, const std::string& message, int code = -1)
{
	json::Json response = json::Json::MakeObject ();
	response["id"] = request["id"];
	response["ok"] = false;
	response["error"] = message;
	if (code >= 0)
		response["code"] = code;
	return response;
}

// ---------------------------------------------------------------- type mapping

static bool TypeFromString (const std::string& name, API_ElemTypeID& typeID)
{
	const std::string type = Lower (name);
	if (type.empty () || type == "all" || type == "*") { typeID = API_ZombieElemID; return true; }
	if (type == "wall" || type == "walls")       { typeID = API_WallID;   return true; }
	if (type == "window" || type == "windows")   { typeID = API_WindowID; return true; }
	if (type == "door" || type == "doors")       { typeID = API_DoorID;   return true; }
	if (type == "object" || type == "objects")   { typeID = API_ObjectID; return true; }
	if (type == "lamp" || type == "light")       { typeID = API_LampID;   return true; }
	if (type == "skylight")                      { typeID = API_SkylightID; return true; }
	if (type == "slab" || type == "slabs")       { typeID = API_SlabID;   return true; }
	if (type == "roof" || type == "roofs")       { typeID = API_RoofID;   return true; }
	if (type == "column" || type == "columns")   { typeID = API_ColumnID; return true; }
	if (type == "beam" || type == "beams")       { typeID = API_BeamID;   return true; }
	if (type == "zone" || type == "zones")       { typeID = API_ZoneID;   return true; }
	if (type == "mesh" || type == "meshes")      { typeID = API_MeshID;   return true; }
	return false;
}

static std::string TypeName (API_ElemTypeID typeID)
{
	switch (typeID) {
		case API_WallID:       return "wall";
		case API_ColumnID:     return "column";
		case API_BeamID:       return "beam";
		case API_WindowID:     return "window";
		case API_DoorID:       return "door";
		case API_ObjectID:     return "object";
		case API_LampID:       return "lamp";
		case API_SlabID:       return "slab";
		case API_RoofID:       return "roof";
		case API_MeshID:       return "mesh";
		case API_ZoneID:       return "zone";
		case API_SkylightID:   return "skylight";
		case API_HatchID:      return "hatch";
		case API_MorphID:      return "morph";
		case API_StairID:      return "stair";
		default:               return "type-" + std::to_string (static_cast<int> (typeID));
	}
}

// ---------------------------------------------------------------- element helpers

static json::Json ElementToJson (const API_Element& element)
{
	const API_ElemTypeID typeID = element.header.typeID;
	json::Json item = json::Json::MakeObject ();

	item["guid"]  = U2U8 (APIGuidToString (element.header.guid));
	item["type"]  = TypeName (typeID);
	item["floor"] = static_cast<int> (element.header.floorInd);
	item["layer"] = static_cast<int> (element.header.layer);

	switch (typeID) {
		case API_WallID: {
			const double dx = element.wall.endC.x - element.wall.begC.x;
			const double dy = element.wall.endC.y - element.wall.begC.y;
			item["x1"]        = element.wall.begC.x * 1000.0;
			item["y1"]        = element.wall.begC.y * 1000.0;
			item["x2"]        = element.wall.endC.x * 1000.0;
			item["y2"]        = element.wall.endC.y * 1000.0;
			item["length"]    = std::sqrt (dx * dx + dy * dy) * 1000.0;
			item["height"]    = element.wall.height * 1000.0;
			item["thickness"] = element.wall.thickness * 1000.0;
			break;
		}
		case API_WindowID:
		case API_DoorID: {
			item["owner"]  = U2U8 (APIGuidToString (element.window.owner));
			item["offset"] = element.window.objLoc * 1000.0;
			item["width"]  = element.window.openingBase.width * 1000.0;
			item["height"] = element.window.openingBase.height * 1000.0;
			item["libInd"] = static_cast<int> (element.window.openingBase.libInd);

			if (element.window.openingBase.libInd >= 0) {
				API_LibPart libPart = {};
				libPart.index = element.window.openingBase.libInd;
				if (ACAPI_LibPart_Get (&libPart) == NoError) {
					item["libraryPart"] = U2U8 (GS::UniString (libPart.docu_UName));
					if (libPart.location != nullptr) {
						delete libPart.location;
						libPart.location = nullptr;
					}
				}
			}
			break;
		}
		default:
			break;
	}

	return item;
}

// ---------------------------------------------------------------- commands

static json::Json CmdStatus (const json::Json& request, const std::wstring& windowTitle)
{
	API_ServerApplicationInfo serverInfo = {};
	ACAPI_Environment (APIEnv_ApplicationID, &serverInfo, nullptr);

	const std::string title = W2U8 (windowTitle);

	json::Json result = json::Json::MakeObject ();
	result["alive"]            = true;
	result["addon"]            = "AC20 Bridge";
	result["addonVersion"]     = AC20BRIDGE_VERSION;
	result["archicadVersion"]  = static_cast<int> (serverInfo.mainVersion);
	result["release"]          = static_cast<int> (serverInfo.releaseVersion);
	result["build"]            = static_cast<int> (serverInfo.buildNum);
	result["title"]            = title;
	result["project"]          = ProjectNameFromTitle (title);
	result["endpoint"]         = "127.0.0.1:" + std::to_string (AC20BRIDGE_PORT);
	result["mainThread"]       = true;
	return Ok (request, result);
}

static json::Json CmdWall (const json::Json& request)
{
	if (!request["x1"].IsNumber () || !request["y1"].IsNumber () ||
		!request["x2"].IsNumber () || !request["y2"].IsNumber ()) {
		return Err (request, "wall needs numeric x1 y1 x2 y2 (mm)");
	}

	const double x1 = request["x1"].AsNumber ();
	const double y1 = request["y1"].AsNumber ();
	const double x2 = request["x2"].AsNumber ();
	const double y2 = request["y2"].AsNumber ();

	API_Element element = {};
	element.header.typeID = API_WallID;

	GSErrCode err = ACAPI_Element_GetDefaults (&element, nullptr);
	if (err != NoError)
		return Err (request, "ACAPI_Element_GetDefaults failed", err);

	element.wall.begC.x = x1 / 1000.0;
	element.wall.begC.y = y1 / 1000.0;
	element.wall.endC.x = x2 / 1000.0;
	element.wall.endC.y = y2 / 1000.0;

	if (request["height"].IsNumber () && request["height"].AsNumber () > 0.0)
		element.wall.height = request["height"].AsNumber () / 1000.0;
	if (request["thickness"].IsNumber () && request["thickness"].AsNumber () > 0.0)
		element.wall.thickness = request["thickness"].AsNumber () / 1000.0;

	err = ACAPI_CallUndoableCommand ("ac20ctl: create wall",
		[&] () -> GSErrCode {
			return ACAPI_Element_Create (&element, nullptr);
		});
	if (err != NoError)
		return Err (request, "ACAPI_Element_Create failed", err);

	const double dx = element.wall.endC.x - element.wall.begC.x;
	const double dy = element.wall.endC.y - element.wall.begC.y;

	json::Json result = json::Json::MakeObject ();
	result["guid"]      = U2U8 (APIGuidToString (element.header.guid));
	result["x1"]        = x1;
	result["y1"]        = y1;
	result["x2"]        = x2;
	result["y2"]        = y2;
	result["length"]    = std::sqrt (dx * dx + dy * dy) * 1000.0;
	result["height"]    = element.wall.height * 1000.0;
	result["thickness"] = element.wall.thickness * 1000.0;
	return Ok (request, result);
}

static json::Json CmdList (const json::Json& request)
{
	API_ElemTypeID typeID = API_ZombieElemID;
	const std::string requestedType = request["type"].AsString ("all");
	if (!TypeFromString (requestedType, typeID))
		return Err (request, "unknown element type: " + requestedType);

	GS::Array<API_Guid> list;
	const GSErrCode err = ACAPI_Element_GetElemList (typeID, &list);
	if (err != NoError)
		return Err (request, "ACAPI_Element_GetElemList failed", err);

	json::Json items = json::Json::MakeArray ();
	for (const API_Guid& guid : list) {
		API_Elem_Head head = {};
		head.guid = guid;
		if (ACAPI_Element_GetHeader (&head) != NoError)
			continue;

		API_Element element = {};
		element.header.typeID = head.typeID;
		element.header.guid   = guid;
		if (ACAPI_Element_Get (&element) != NoError)
			continue;

		items.Push (ElementToJson (element));
	}

	json::Json result = json::Json::MakeObject ();
	result["type"]  = requestedType;
	result["count"] = static_cast<int> (items.Size ());
	result["items"] = items;
	return Ok (request, result);
}

static json::Json CmdPlaceWindow (const json::Json& request)
{
	const std::string wallGuidText = request["wall"].AsString ();
	const std::string name = request["name"].AsString ("AU Multi Window");

	if (wallGuidText.empty ())
		return Err (request, "place-window needs a wall guid");
	if (!request["offset"].IsNumber ())
		return Err (request, "place-window needs a numeric offset in mm");

	const double offsetMm = request["offset"].AsNumber ();
	const API_Guid wallGuid = APIGuidFromString (wallGuidText.c_str ());
	if (wallGuid == APINULLGuid)
		return Err (request, "invalid wall guid: " + wallGuidText);

	API_Element wall = {};
	wall.header.typeID = API_WallID;
	wall.header.guid   = wallGuid;
	GSErrCode err = ACAPI_Element_Get (&wall);
	if (err != NoError)
		return Err (request, "wall not found: " + wallGuidText, err);

	const double wallLength = std::sqrt (
		(wall.wall.endC.x - wall.wall.begC.x) * (wall.wall.endC.x - wall.wall.begC.x) +
		(wall.wall.endC.y - wall.wall.begC.y) * (wall.wall.endC.y - wall.wall.begC.y));
	const double offsetM = offsetMm / 1000.0;
	if (offsetM < 0.0 || offsetM > wallLength)
		return Err (request, "offset is outside the wall length");

	API_LibPart libPart = {};
	libPart.typeID = APILib_WindowID;
	GS::ucscpy (libPart.docu_UName, U8 (name).ToUStr ());

	err = ACAPI_LibPart_Search (&libPart, false);
	if (libPart.location != nullptr) {
		delete libPart.location;
		libPart.location = nullptr;
	}
	if (err != NoError)
		return Err (request, "library part not found: " + name, err);

	API_Element element = {};
	API_ElementMemo memo = {};
	element.header.typeID = API_WindowID;

	err = ACAPI_Element_GetDefaults (&element, &memo);
	if (err != NoError) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "ACAPI_Element_GetDefaults (window) failed", err);
	}

	double width  = element.window.openingBase.width;
	double height = element.window.openingBase.height;

	API_ParamOwnerType paramOwner = {};
	paramOwner.libInd = libPart.index;
	paramOwner.typeID = API_WindowID;
	if (ACAPI_Goodies (APIAny_OpenParametersID, &paramOwner, nullptr) == NoError) {
		API_GetParamsType getParams = {};
		if (ACAPI_Goodies (APIAny_GetActParametersID, &getParams, nullptr) == NoError) {
			if (getParams.params != nullptr) {
				ACAPI_DisposeAddParHdl (&memo.params);
				memo.params = getParams.params;
			}
			if (getParams.a > 0.0)
				width = getParams.a;
			if (getParams.b > 0.0)
				height = getParams.b;
		}
		ACAPI_Goodies (APIAny_CloseParametersID, nullptr, nullptr);
	}

	element.window.owner = wallGuid;
	element.window.objLoc = offsetM;
	element.window.openingBase.libInd = libPart.index;
	if (width > 0.0)
		element.window.openingBase.width = width;
	if (height > 0.0)
		element.window.openingBase.height = height;

	err = ACAPI_CallUndoableCommand ("ac20ctl: place window",
		[&] () -> GSErrCode {
			return ACAPI_Element_Create (&element, &memo);
		});

	ACAPI_DisposeElemMemoHdls (&memo);

	if (err != NoError)
		return Err (request, "ACAPI_Element_Create failed", err);

	json::Json result = json::Json::MakeObject ();
	result["guid"]        = U2U8 (APIGuidToString (element.header.guid));
	result["wall"]        = wallGuidText;
	result["offset"]      = offsetMm;
	result["libraryPart"] = name;
	result["width"]       = width * 1000.0;
	result["height"]      = height * 1000.0;
	return Ok (request, result);
}

static json::Json CmdSetParam (const json::Json& request)
{
	const std::string guidText  = request["guid"].AsString ();
	const std::string paramName = request["name"].AsString ();

	if (guidText.empty ())
		return Err (request, "set-param needs an element guid");
	if (paramName.empty ())
		return Err (request, "set-param needs a parameter name");
	if (request["value"].IsNull ())
		return Err (request, "set-param needs a value");

	const API_Guid guid = APIGuidFromString (guidText.c_str ());
	if (guid == APINULLGuid)
		return Err (request, "invalid guid: " + guidText);

	API_Elem_Head head = {};
	head.guid = guid;
	GSErrCode err = ACAPI_Element_GetHeader (&head);
	if (err != NoError)
		return Err (request, "element not found: " + guidText, err);

	if (head.typeID != API_WindowID && head.typeID != API_DoorID &&
		head.typeID != API_ObjectID && head.typeID != API_LampID &&
		head.typeID != API_SkylightID) {
		return Err (request, "element type has no GDL parameters");
	}

	API_Element element = {};
	element.header.typeID = head.typeID;
	element.header.guid   = guid;
	err = ACAPI_Element_Get (&element);
	if (err != NoError)
		return Err (request, "ACAPI_Element_Get failed", err);

	API_ElementMemo memo = {};
	err = ACAPI_Element_GetMemo (guid, &memo, APIMemoMask_AddPars);
	if (err != NoError) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "ACAPI_Element_GetMemo failed", err);
	}
	if (memo.params == nullptr) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "element has no parameters");
	}

	const Int32 count = static_cast<Int32> (
		BMGetHandleSize (reinterpret_cast<GSHandle> (memo.params)) / sizeof (API_AddParType));

	Int32 found = -1;
	for (Int32 i = 0; i < count; ++i) {
		if (_stricmp ((*memo.params)[i].name, paramName.c_str ()) == 0) {
			found = i;
			break;
		}
	}
	if (found < 0) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "parameter not found: " + paramName);
	}

	API_AddParType& parameter = (*memo.params)[found];
	if (parameter.typeMod == API_ParArray) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "array parameters are not supported by this proof of concept");
	}
	if (parameter.typeID == APIParT_Separator || parameter.typeID == APIParT_Title) {
		ACAPI_DisposeElemMemoHdls (&memo);
		return Err (request, "parameter has no value: " + paramName);
	}

	const API_AddParID parameterType = parameter.typeID;

	json::Json storedValue;
	if (parameter.typeID == APIParT_CString) {
		const std::string text = request["value"].IsString ()
			? request["value"].AsString ()
			: request["value"].ToString ();
		GS::ucscpy (parameter.value.uStr, U8 (text).ToUStr ());
		storedValue = text;
	} else {
		double numericValue = request["value"].IsNumber ()
			? request["value"].AsNumber ()
			: std::atof (request["value"].AsString ().c_str ());
		parameter.value.real = numericValue;
		storedValue = numericValue;
	}

	API_Element mask = {};
	ACAPI_ELEMENT_MASK_CLEAR (mask);

	err = ACAPI_CallUndoableCommand ("ac20ctl: set parameter",
		[&] () -> GSErrCode {
			return ACAPI_Element_Change (&element, &mask, &memo, APIMemoMask_AddPars, true);
		});

	ACAPI_DisposeElemMemoHdls (&memo);

	if (err != NoError)
		return Err (request, "ACAPI_Element_Change failed", err);

	json::Json result = json::Json::MakeObject ();
	result["guid"]      = guidText;
	result["name"]      = paramName;
	result["value"]     = storedValue;
	result["paramType"] = static_cast<int> (parameterType);
	result["element"]   = TypeName (head.typeID);
	return Ok (request, result);
}

// ---------------------------------------------------------------- entry point

std::string HandleRequest (const std::string& requestLine, const std::wstring& windowTitle)
{
	json::Json request;
	try {
		request = json::Json::Parse (requestLine);
	} catch (const std::exception& ex) {
		return Err (json::Json (), std::string ("invalid JSON: ") + ex.what ()).ToString ();
	}

	try {
		const std::string command = request["cmd"].AsString ();
		if (command == "status")
			return CmdStatus (request, windowTitle).ToString ();
		if (command == "wall")
			return CmdWall (request).ToString ();
		if (command == "list")
			return CmdList (request).ToString ();
		if (command == "place-window")
			return CmdPlaceWindow (request).ToString ();
		if (command == "set-param")
			return CmdSetParam (request).ToString ();

		return Err (request, "unknown command: " + command).ToString ();
	} catch (const std::exception& ex) {
		return Err (request, std::string ("bridge error: ") + ex.what ()).ToString ();
	}
}
