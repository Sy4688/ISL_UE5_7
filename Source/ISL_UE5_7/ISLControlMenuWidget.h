// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "ISLControlMenuWidget.generated.h"

class UButton;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FISLSignRequested, const FString&, SignName);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FISLAvatarRequested, FName, AvatarName);

/**
 * Native base of WBP_ControlMenu. The layout stays in the Widget Blueprint, whose buttons
 * must keep the names of the BindWidget properties below.
 */
UCLASS(Abstract)
class ISL_UE5_7_API UISLControlMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** A number button was clicked: SignName is "1" to "4". */
	UPROPERTY(BlueprintAssignable, Category = "ISL")
	FISLSignRequested OnSignRequested;

	/** An avatar button was clicked: AvatarName is "Vivian" or "Kioko". */
	UPROPERTY(BlueprintAssignable, Category = "ISL")
	FISLAvatarRequested OnAvatarRequested;

protected:
	virtual void NativeOnInitialized() override;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_1;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_2;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_3;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_4;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_Vivian;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_Kioko;

private:
	UFUNCTION()
	void HandleButton1Clicked();

	UFUNCTION()
	void HandleButton2Clicked();

	UFUNCTION()
	void HandleButton3Clicked();

	UFUNCTION()
	void HandleButton4Clicked();

	UFUNCTION()
	void HandleVivianClicked();

	UFUNCTION()
	void HandleKiokoClicked();
};
