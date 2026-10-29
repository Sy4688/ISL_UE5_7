// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"

/** One block of a gloss .srt file. */
struct FISLSubtitle
{
	double Start = 0.0;
	double End = 0.0;
	FString Text;
	TArray<FString> Words;
};

/** A sign as the Chrome extension sends it: at SendTime seconds into the video, at Speed. */
struct FISLScheduledSign
{
	FString SignName;
	double SendTime = 0.0;
	float Speed = 1.f;
	int32 SubtitleIndex = INDEX_NONE;
};

/**
 * The Chrome extension's subtitle timing, ported so the extension can be simulated inside Unreal.
 * Mirrors parseSRT in content.js and processSubtitles in speed-calculator.js (thesis Algorithm 1);
 * keep them in step when either side changes.
 */
namespace ISLSubtitles
{
	/** Overlap between consecutive signs assumed by speed-calculator.js (BLEND_TIME). */
	inline constexpr float BlendTime = 0.25f;
	inline constexpr float MinSpeed = 1.f;
	inline constexpr float MaxSpeed = 3.f;

	/** Parses .srt text into blocks that have text. */
	ISL_UE5_7_API TArray<FISLSubtitle> ParseSrt(const FString& Content);

	/** The sign name the extension sends for a subtitle word: lower case, letters and digits only. */
	ISL_UE5_7_API FString ToSignName(const FString& Word);

	/**
	 * Computes each sign's send time and speed: each block's signs are sped up to fit between its start and
	 * the next block's start. GetDuration returns a sign's length at speed 1, or 0 if it is unknown (counted as 1 s).
	 */
	ISL_UE5_7_API TArray<FISLScheduledSign> Schedule(TConstArrayView<FISLSubtitle> Subtitles, TFunctionRef<float(const FString&)> GetDuration);
}
