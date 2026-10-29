// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "ISLSignTiming.generated.h"

class UAnimMontage;

/**
 * Where the signing happens inside a montage, in montage seconds.
 * The mocap clips start and end with the hands resting, so a sign that follows another sign skips the
 * lift from rest and the drop back to it: it plays from SignStart to SignEnd.
 * Most clips also start with a T-pose frame left over from the mocap, which is never played.
 *
 *   0 ... MotionStart ... SignStart ======= SignEnd ... MotionEnd ... Length
 *   rest   hands lift      signing space            hands drop     rest
 */
USTRUCT(BlueprintType)
struct FISLSignTiming
{
	GENERATED_BODY()

	/** False when the clip is nothing but the T-pose: its animation was lost on import or retarget. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	bool bHasMotion = false;

	/** Montage length. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	float Length = 0.f;

	/** The hands start leaving the rest pose. A sign played from rest starts here. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	float MotionStart = 0.f;

	/** The hands have reached signing space. A sign that follows another sign starts here. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	float SignStart = 0.f;

	/** The hands start dropping back to rest. The next sign takes over here. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	float SignEnd = 0.f;

	/** The hands are back at rest. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "ISL")
	float MotionEnd = 0.f;

	/** Montage seconds from SignStart to SignEnd. */
	float GetSignDuration() const { return SignEnd - SignStart; }
};

/** How the wrist movement in a montage is read to find its FISLSignTiming. */
USTRUCT(BlueprintType)
struct FISLSignTimingSettings
{
	GENERATED_BODY()

	/** Bones whose movement is the signing: the wrists. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL")
	TArray<FName> HandBones = { TEXT("hand_l"), TEXT("hand_r") };

	/** Montage samples per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "5", ClampMax = "120"))
	float SampleRate = 30.f;

	/** A hand this far (cm) from where it rests has started moving. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "0"))
	float MotionThreshold = 3.f;

	/**
	 * A hand has reached signing space once it is this fraction of its greatest distance from rest.
	 * Lower keeps more of the lift and drop; higher cuts closer to the sign.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "0", ClampMax = "1"))
	float SigningSpaceFraction = 0.6f;

	/** A clip whose hands travel less than this (cm) from rest is not trimmed: it holds no lift or drop to cut. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "0"))
	float MinTravel = 10.f;

	/**
	 * Samples where every hand is at least this far (cm) to the side of the body are the mocap T-pose.
	 * Sideways is component-space X, as on MetaHuman skeletons; in the T-pose the wrists are about 61 cm out.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "0"))
	float TPoseHandSpread = 45.f;
};

/** Component-space positions of FISLSignTimingSettings::HandBones at one montage time. */
struct FISLHandSample
{
	float Time = 0.f;
	TArray<FVector, TInlineAllocator<2>> Positions;
};

namespace ISLSignTiming
{
	/** Samples the hand bones over the whole montage. Returns false if the montage has no animation to sample. */
	ISL_UE5_7_API bool SampleHands(const UAnimMontage& Montage, const FISLSignTimingSettings& Settings, TArray<FISLHandSample>& OutSamples);

	/** Whether Sample is the mocap T-pose. */
	ISL_UE5_7_API bool IsTPose(const FISLHandSample& Sample, const FISLSignTimingSettings& Settings);

	/** Finds the signing part of Samples, taken from a montage of the given length. */
	ISL_UE5_7_API FISLSignTiming ComputeTiming(TConstArrayView<FISLHandSample> Samples, float Length, const FISLSignTimingSettings& Settings);

	/** SampleHands then ComputeTiming. A montage that cannot be sampled gets bHasMotion false. */
	ISL_UE5_7_API FISLSignTiming Analyze(const UAnimMontage& Montage, const FISLSignTimingSettings& Settings);
}
