// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "ISLAnimInstance.generated.h"

/**
 * Native base of ABP_ISL. The AnimGraph (Input Pose -> DefaultSlot -> Output Pose) stays in the
 * Anim Blueprint; per-frame animation logic and variables the graph reads belong here.
 */
UCLASS()
class ISL_UE5_7_API UISLAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
};
