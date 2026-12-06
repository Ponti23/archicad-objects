// *****************************************************************************
// General settings for AddOn development
//
// This file is normally copied from the API Development Kit example sources.
// It is kept here so the bridge compiles against whichever AC20 DevKit the
// owner installs; the DevKit itself is not committed to this repository.
// *****************************************************************************

#ifndef _APIENVIR_H_
#define _APIENVIR_H_


#if defined (_MSC_VER)
	#if !defined (WINDOWS)
		#define WINDOWS
	#endif
#endif

#if defined (WINDOWS)
	#include "Win32Interface.hpp"
	#pragma warning (disable: 4068)
#endif

#if defined (macintosh)
	#include <CoreServices/CoreServices.h>
#endif

#if !defined (ACExtension)
	#define ACExtension
#endif


#endif
