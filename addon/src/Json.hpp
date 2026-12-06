// *****************************************************************************
// Minimal JSON value, parser and writer for the AC20 bridge wire protocol.
//
// The bridge only ever exchanges small one-line JSON objects. Keeping a tiny
// dependency-free implementation here avoids adding a third-party library to
// an Archicad 20 add-on built with the VS2015/v140 toolset.
// *****************************************************************************

#ifndef AC20BRIDGE_JSON_HPP
#define AC20BRIDGE_JSON_HPP

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace ac20json {

class Json {
public:
	enum class Type { Null, Bool, Number, String, Array, Object };

	Type        type   = Type::Null;
	bool        boolean = false;
	double      number  = 0.0;
	std::string string;
	std::vector<Json> array;
	std::map<std::string, Json> object;

	Json () = default;
	Json (bool b) : type (Type::Bool), boolean (b) {}
	Json (double n) : type (Type::Number), number (n) {}
	Json (int n) : type (Type::Number), number (static_cast<double> (n)) {}
	Json (const char* s) : type (Type::String), string (s != nullptr ? s : "") {}
	Json (const std::string& s) : type (Type::String), string (s) {}

	static Json MakeObject () { Json j; j.type = Type::Object; return j; }
	static Json MakeArray ()  { Json j; j.type = Type::Array;  return j; }

	bool IsNull ()   const { return type == Type::Null; }
	bool IsBool ()   const { return type == Type::Bool; }
	bool IsNumber () const { return type == Type::Number; }
	bool IsString () const { return type == Type::String; }
	bool IsArray ()  const { return type == Type::Array; }
	bool IsObject () const { return type == Type::Object; }
	bool IsTrue ()   const { return type == Type::Bool && boolean; }

	const Json& operator[] (const std::string& key) const
	{
		static const Json nullValue;
		if (type != Type::Object)
			return nullValue;
		std::map<std::string, Json>::const_iterator it = object.find (key);
		return it == object.end () ? nullValue : it->second;
	}

	Json& operator[] (const std::string& key)
	{
		if (type != Type::Object)
			type = Type::Object;
		return object[key];
	}

	std::string AsString (const std::string& def = std::string ()) const
	{
		if (type == Type::String)
			return string;
		if (type == Type::Number) {
			std::ostringstream os;
			os << std::setprecision (15) << number;
			return os.str ();
		}
		if (type == Type::Bool)
			return boolean ? "true" : "false";
		return def;
	}

	double AsNumber (double def = 0.0) const
	{
		if (type == Type::Number)
			return number;
		if (type == Type::String)
			return std::strtod (string.c_str (), nullptr);
		if (type == Type::Bool)
			return boolean ? 1.0 : 0.0;
		return def;
	}

	bool AsBool (bool def = false) const
	{
		if (type == Type::Bool)
			return boolean;
		if (type == Type::Number)
			return number != 0.0;
		if (type == Type::String)
			return string == "true" || string == "1";
		return def;
	}

	std::size_t Size () const
	{
		if (type == Type::Array)
			return array.size ();
		if (type == Type::Object)
			return object.size ();
		return 0;
	}

	void Set (const std::string& key, const Json& value)
	{
		(*this)[key] = value;
	}

	void Push (const Json& value)
	{
		if (type != Type::Array) {
			type = Type::Array;
			array.clear ();
		}
		array.push_back (value);
	}

	std::string ToString () const
	{
		std::ostringstream os;
		Write (os);
		return os.str ();
	}

	static Json Parse (const std::string& text)
	{
		Parser parser (text);
		Json value = parser.ParseValue ();
		parser.SkipWs ();
		if (!parser.AtEnd ())
			throw std::runtime_error ("trailing characters after JSON value");
		return value;
	}

private:
	static void Escape (const std::string& s, std::ostringstream& os)
	{
		os << '"';
		for (std::size_t i = 0; i < s.size (); ++i) {
			unsigned char c = static_cast<unsigned char> (s[i]);
			switch (c) {
				case '"':  os << "\\\""; break;
				case '\\': os << "\\\\"; break;
				case '\b': os << "\\b";  break;
				case '\f': os << "\\f";  break;
				case '\n': os << "\\n";  break;
				case '\r': os << "\\r";  break;
				case '\t': os << "\\t";  break;
				default:
					if (c < 0x20) {
						os << "\\u" << std::hex << std::setw (4) << std::setfill ('0')
						   << static_cast<int> (c) << std::dec << std::setfill (' ');
					} else {
						os << c;
					}
					break;
			}
		}
		os << '"';
	}

	void Write (std::ostringstream& os) const
	{
		switch (type) {
			case Type::Null:
				os << "null";
				break;
			case Type::Bool:
				os << (boolean ? "true" : "false");
				break;
			case Type::Number:
				if (!std::isfinite (number)) {
					os << "null";
				} else if (std::floor (number) == number && std::fabs (number) < 1.0e15) {
					os << static_cast<long long> (number);
				} else {
					std::ostringstream n;
					n << std::setprecision (15) << number;
					os << n.str ();
				}
				break;
			case Type::String:
				Escape (string, os);
				break;
			case Type::Array:
				os << '[';
				for (std::size_t i = 0; i < array.size (); ++i) {
					if (i != 0)
						os << ',';
					array[i].Write (os);
				}
				os << ']';
				break;
			case Type::Object: {
				os << '{';
				bool first = true;
				for (std::map<std::string, Json>::const_iterator it = object.begin ();
					 it != object.end (); ++it) {
					if (!first)
						os << ',';
					first = false;
					Escape (it->first, os);
					os << ':';
					it->second.Write (os);
				}
				os << '}';
				break;
			}
		}
	}

	class Parser {
	public:
		explicit Parser (const std::string& s) : text (s), pos (0) {}

		Json ParseValue ()
		{
			SkipWs ();
			if (AtEnd ())
				throw std::runtime_error ("unexpected end of JSON");
			const char c = text[pos];
			if (c == '{') return ParseObject ();
			if (c == '[') return ParseArray ();
			if (c == '"') return Json (ParseString ());
			if (c == 't') { Expect ("true");  return Json (true); }
			if (c == 'f') { Expect ("false"); return Json (false); }
			if (c == 'n') { Expect ("null");  return Json (); }
			if (c == '-' || (c >= '0' && c <= '9'))
				return ParseNumber ();
			throw std::runtime_error ("invalid JSON value");
		}

		void SkipWs ()
		{
			while (!AtEnd ()) {
				const char c = text[pos];
				if (c == ' ' || c == '\t' || c == '\r' || c == '\n')
					++pos;
				else
					break;
			}
		}

		bool AtEnd () const { return pos >= text.size (); }

	private:
		void Expect (const char* literal)
		{
			const std::size_t n = std::strlen (literal);
			if (text.compare (pos, n, literal) != 0)
				throw std::runtime_error ("invalid JSON literal");
			pos += n;
		}

		Json ParseObject ()
		{
			Json result = Json::MakeObject ();
			++pos; // '{'
			SkipWs ();
			if (!AtEnd () && text[pos] == '}') {
				++pos;
				return result;
			}
			while (true) {
				SkipWs ();
				if (AtEnd () || text[pos] != '"')
					throw std::runtime_error ("expected object key");
				const std::string key = ParseString ();
				SkipWs ();
				if (AtEnd () || text[pos] != ':')
					throw std::runtime_error ("expected ':'");
				++pos;
				result.object[key] = ParseValue ();
				SkipWs ();
				if (AtEnd ())
					throw std::runtime_error ("unterminated object");
				if (text[pos] == ',') { ++pos; continue; }
				if (text[pos] == '}') { ++pos; break; }
				throw std::runtime_error ("expected ',' or '}'");
			}
			return result;
		}

		Json ParseArray ()
		{
			Json result = Json::MakeArray ();
			++pos; // '['
			SkipWs ();
			if (!AtEnd () && text[pos] == ']') {
				++pos;
				return result;
			}
			while (true) {
				result.array.push_back (ParseValue ());
				SkipWs ();
				if (AtEnd ())
					throw std::runtime_error ("unterminated array");
				if (text[pos] == ',') { ++pos; continue; }
				if (text[pos] == ']') { ++pos; break; }
				throw std::runtime_error ("expected ',' or ']'");
			}
			return result;
		}

		std::string ParseString ()
		{
			++pos; // opening quote
			std::string out;
			while (!AtEnd ()) {
				const char c = text[pos++];
				if (c == '"')
					return out;
				if (c == '\\') {
					if (AtEnd ())
						break;
					const char e = text[pos++];
					switch (e) {
						case '"':  out.push_back ('"');  break;
						case '\\': out.push_back ('\\'); break;
						case '/':  out.push_back ('/');  break;
						case 'b':  out.push_back ('\b'); break;
						case 'f':  out.push_back ('\f'); break;
						case 'n':  out.push_back ('\n'); break;
						case 'r':  out.push_back ('\r'); break;
						case 't':  out.push_back ('\t'); break;
						case 'u':  AppendUtf8 (out, ParseHex4 ()); break;
						default:
							throw std::runtime_error ("invalid string escape");
					}
				} else {
					out.push_back (c);
				}
			}
			throw std::runtime_error ("unterminated string");
		}

		unsigned ParseHex4 ()
		{
			if (pos + 4 > text.size ())
				throw std::runtime_error ("invalid \\u escape");
			unsigned value = 0;
			for (int i = 0; i < 4; ++i) {
				const char c = text[pos++];
				value <<= 4;
				if (c >= '0' && c <= '9')      value |= static_cast<unsigned> (c - '0');
				else if (c >= 'a' && c <= 'f') value |= static_cast<unsigned> (c - 'a' + 10);
				else if (c >= 'A' && c <= 'F') value |= static_cast<unsigned> (c - 'A' + 10);
				else throw std::runtime_error ("invalid hex digit in \\u escape");
			}
			return value;
		}

		static void AppendUtf8 (std::string& out, unsigned cp)
		{
			if (cp <= 0x7F) {
				out.push_back (static_cast<char> (cp));
			} else if (cp <= 0x7FF) {
				out.push_back (static_cast<char> (0xC0 | (cp >> 6)));
				out.push_back (static_cast<char> (0x80 | (cp & 0x3F)));
			} else {
				out.push_back (static_cast<char> (0xE0 | (cp >> 12)));
				out.push_back (static_cast<char> (0x80 | ((cp >> 6) & 0x3F)));
				out.push_back (static_cast<char> (0x80 | (cp & 0x3F)));
			}
		}

		Json ParseNumber ()
		{
			const std::size_t start = pos;
			if (text[pos] == '-')
				++pos;
			while (!AtEnd () && text[pos] >= '0' && text[pos] <= '9')
				++pos;
			if (!AtEnd () && text[pos] == '.') {
				++pos;
				while (!AtEnd () && text[pos] >= '0' && text[pos] <= '9')
					++pos;
			}
			if (!AtEnd () && (text[pos] == 'e' || text[pos] == 'E')) {
				++pos;
				if (!AtEnd () && (text[pos] == '+' || text[pos] == '-'))
					++pos;
				while (!AtEnd () && text[pos] >= '0' && text[pos] <= '9')
					++pos;
			}
			return Json (std::strtod (text.substr (start, pos - start).c_str (), nullptr));
		}

		const std::string& text;
		std::size_t pos;
	};
};

} // namespace ac20json

#endif // AC20BRIDGE_JSON_HPP
