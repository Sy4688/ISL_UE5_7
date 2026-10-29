// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLSignTiming.h"

#include "ISL_UE5_7.h"
#include "Algo/AllOf.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/Skeleton.h"
#include "BoneContainer.h"
#include "BonePose.h"

namespace ISLSignTiming
{
	namespace
	{
		/** How far the hands are from where they are in Reference, taking the hand that moved more. */
		float HandDistance(const FISLHandSample& Sample, const FISLHandSample& Reference)
		{
			float Distance = 0.f;
			for (int32 Hand = 0; Hand < Sample.Positions.Num(); ++Hand)
			{
				Distance = FMath::Max(Distance, FVector::Dist(Sample.Positions[Hand], Reference.Positions[Hand]));
			}
			return Distance;
		}

		int32 FirstAtLeast(TConstArrayView<float> Values, float Threshold)
		{
			return Values.IndexOfByPredicate([Threshold](float Value) { return Value >= Threshold; });
		}

		int32 LastAtLeast(TConstArrayView<float> Values, float Threshold)
		{
			for (int32 Index = Values.Num() - 1; Index >= 0; --Index)
			{
				if (Values[Index] >= Threshold)
				{
					return Index;
				}
			}
			return INDEX_NONE;
		}
	}

	bool SampleHands(const UAnimMontage& Montage, const FISLSignTimingSettings& Settings, TArray<FISLHandSample>& OutSamples)
	{
		OutSamples.Reset();

		USkeleton* Skeleton = Montage.GetSkeleton();
		if (!Skeleton || Montage.SlotAnimTracks.IsEmpty() || Montage.GetPlayLength() <= 0.f)
		{
			return false;
		}
		const FAnimTrack& Track = Montage.SlotAnimTracks[0].AnimTrack;
		const FReferenceSkeleton& RefSkeleton = Skeleton->GetReferenceSkeleton();

		// Evaluate only the hands and the bones between them and the root.
		TArray<int32> HandBoneIndices;
		TSet<FBoneIndexType> ChainBones;
		for (const FName& BoneName : Settings.HandBones)
		{
			const int32 BoneIndex = RefSkeleton.FindBoneIndex(BoneName);
			if (BoneIndex == INDEX_NONE)
			{
				UE_LOG(LogISL, Warning, TEXT("Sign timing: skeleton %s has no bone %s."), *Skeleton->GetName(), *BoneName.ToString());
				continue;
			}
			HandBoneIndices.Add(BoneIndex);
			for (int32 Bone = BoneIndex; Bone != INDEX_NONE; Bone = RefSkeleton.GetParentIndex(Bone))
			{
				ChainBones.Add(static_cast<FBoneIndexType>(Bone));
			}
		}
		if (HandBoneIndices.IsEmpty())
		{
			return false;
		}
		TArray<FBoneIndexType> RequiredBones = ChainBones.Array();
		RequiredBones.Sort();

		FMemMark Mark(FMemStack::Get());

		FBoneContainer BoneContainer;
		BoneContainer.InitializeTo(RequiredBones, UE::Anim::FCurveFilterSettings(UE::Anim::ECurveFilterMode::DisallowAll), *Skeleton);

		TArray<FCompactPoseBoneIndex, TInlineAllocator<2>> HandCompactIndices;
		for (int32 BoneIndex : HandBoneIndices)
		{
			HandCompactIndices.Add(BoneContainer.GetCompactPoseIndexFromSkeletonPoseIndex(FSkeletonPoseBoneIndex(BoneIndex)));
		}

		FCompactPose Pose;
		Pose.SetBoneContainer(&BoneContainer);
		FBlendedCurve Curve;
		UE::Anim::FStackAttributeContainer Attributes;
		FAnimationPoseData PoseData(Pose, Curve, Attributes);

		const float Length = Montage.GetPlayLength();
		const int32 NumSamples = FMath::Max(2, FMath::CeilToInt(Length * Settings.SampleRate) + 1);
		OutSamples.Reserve(NumSamples);
		for (int32 SampleIndex = 0; SampleIndex < NumSamples; ++SampleIndex)
		{
			const float Time = Length * SampleIndex / (NumSamples - 1);

			const FAnimSegment* Segment = Track.GetSegmentAtTime(Time);
			float AnimTime = 0.f;
			const UAnimSequenceBase* Anim = Segment ? Segment->GetAnimationData(Time, AnimTime) : nullptr;
			if (!Anim)
			{
				continue;
			}

			Pose.ResetToRefPose();
			Curve.InitFrom(BoneContainer);
			Anim->GetAnimationPose(PoseData, FAnimExtractContext(static_cast<double>(AnimTime)));

			FISLHandSample& Sample = OutSamples.AddDefaulted_GetRef();
			Sample.Time = Time;
			for (const FCompactPoseBoneIndex& HandIndex : HandCompactIndices)
			{
				FTransform ComponentTransform = Pose[HandIndex];
				for (FCompactPoseBoneIndex Parent = BoneContainer.GetParentBoneIndex(HandIndex); Parent.IsValid(); Parent = BoneContainer.GetParentBoneIndex(Parent))
				{
					ComponentTransform *= Pose[Parent];
				}
				Sample.Positions.Add(ComponentTransform.GetLocation());
			}
		}

		return OutSamples.Num() >= 2;
	}

	bool IsTPose(const FISLHandSample& Sample, const FISLSignTimingSettings& Settings)
	{
		return !Sample.Positions.IsEmpty() && Algo::AllOf(Sample.Positions, [&Settings](const FVector& Position)
		{
			return FMath::Abs(Position.X) >= Settings.TPoseHandSpread;
		});
	}

	FISLSignTiming ComputeTiming(TConstArrayView<FISLHandSample> AllSamples, float Length, const FISLSignTimingSettings& Settings)
	{
		FISLSignTiming Timing;
		Timing.Length = Length;
		Timing.SignEnd = Length;
		Timing.MotionEnd = Length;

		// Leave out the T-pose frames the mocap clips start with.
		auto IsSigning = [&Settings](const FISLHandSample& Sample) { return !IsTPose(Sample, Settings); };
		const int32 First = AllSamples.IndexOfByPredicate(IsSigning);
		const int32 Last = AllSamples.FindLastByPredicate(IsSigning);
		if (First == INDEX_NONE || Last <= First)
		{
			return Timing;
		}
		const TConstArrayView<FISLHandSample> Samples = AllSamples.Slice(First, Last - First + 1);
		Timing.bHasMotion = true;
		Timing.MotionStart = Samples[0].Time;
		Timing.SignStart = Samples[0].Time;
		Timing.SignEnd = Samples.Last().Time;
		Timing.MotionEnd = Samples.Last().Time;

		TArray<float> FromStart;
		TArray<float> FromEnd;
		for (const FISLHandSample& Sample : Samples)
		{
			FromStart.Add(HandDistance(Sample, Samples[0]));
			FromEnd.Add(HandDistance(Sample, Samples.Last()));
		}
		const float MaxFromStart = FMath::Max(FromStart);
		const float MaxFromEnd = FMath::Max(FromEnd);

		if (MaxFromStart >= Settings.MinTravel)
		{
			// MaxFromStart >= MinTravel > 0, so both searches find a sample.
			const int32 Moving = FirstAtLeast(FromStart, Settings.MotionThreshold);
			const int32 Signing = FirstAtLeast(FromStart, Settings.SigningSpaceFraction * MaxFromStart);
			Timing.SignStart = Samples[FMath::Max(Signing, 0)].Time;
			Timing.MotionStart = FMath::Min(Samples[FMath::Max(Moving - 1, 0)].Time, Timing.SignStart);
		}
		if (MaxFromEnd >= Settings.MinTravel)
		{
			const int32 Moving = LastAtLeast(FromEnd, Settings.MotionThreshold);
			const int32 Signing = LastAtLeast(FromEnd, Settings.SigningSpaceFraction * MaxFromEnd);
			Timing.SignEnd = Samples[FMath::Max(Signing, 0)].Time;
			Timing.MotionEnd = FMath::Max(Samples[FMath::Min(Moving + 1, Samples.Num() - 1)].Time, Timing.SignEnd);
		}

		// A sign whose drop starts before its lift ends (a quick touch, say): keep the whole movement.
		if (Timing.SignEnd <= Timing.SignStart)
		{
			Timing.SignStart = Timing.MotionStart;
			Timing.SignEnd = Timing.MotionEnd;
		}
		return Timing;
	}

	FISLSignTiming Analyze(const UAnimMontage& Montage, const FISLSignTimingSettings& Settings)
	{
		TArray<FISLHandSample> Samples;
		SampleHands(Montage, Settings, Samples);
		return ComputeTiming(Samples, Montage.GetPlayLength(), Settings);
	}
}
