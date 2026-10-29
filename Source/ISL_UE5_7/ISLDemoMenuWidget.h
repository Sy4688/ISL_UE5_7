// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "ISLDemoMenuWidget.generated.h"

class AISLController;
class UButton;
class UTextBlock;

/**
 * Native base of WBP_DemoMenu, the on-screen menu of the packaged SignSaathi demo app.
 * Play signs the controller's TestSentences (what ISL.TestAnimations does), Stop ends them, Quality steps through
 * the graphics quality levels, Exit quits.
 * The layout stays in the Widget Blueprint, whose widgets must keep the names of the BindWidget properties below.
 */
UCLASS(Abstract)
class ISL_UE5_7_API UISLDemoMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** The controller the buttons drive. AISLController sets it when it shows the menu. */
	UPROPERTY(BlueprintReadOnly, Category = "ISL")
	TObjectPtr<AISLController> Controller;

	/** Speed Play signs the test sentences at, like ISL.TestAnimations [speed]. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL", meta = (ClampMin = "1", ClampMax = "3"))
	float DemoSpeed = 1.f;

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_Play;

	UPROPERTY(meta = (BindWidget))
	TObjectPtr<UButton> Button_Stop;

	UPROPERTY(meta = (BindWidgetOptional))
	TObjectPtr<UButton> Button_Exit;

	/** Steps the graphics quality Low, Medium, High, Epic and round again. */
	UPROPERTY(meta = (BindWidgetOptional))
	TObjectPtr<UButton> Button_Quality;

	/** Button_Quality's label: "Quality: Low" and so on, or "Quality: Auto" for the first-run benchmark's mix. */
	UPROPERTY(meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> Text_Quality;

	/** The gloss sentence being signed, in capitals. */
	UPROPERTY(meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> Text_Sentence;

	/** The sign playing now, in capitals. */
	UPROPERTY(meta = (BindWidgetOptional))
	TObjectPtr<UTextBlock> Text_Sign;

private:
	UFUNCTION()
	void HandlePlayClicked();

	UFUNCTION()
	void HandleStopClicked();

	UFUNCTION()
	void HandleExitClicked();

	UFUNCTION()
	void HandleQualityClicked();

	/** The sentence last shown, kept on screen while its final sign finishes after the subtitle ends. */
	FString ShownSentence;
};
