// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ISLMenuContainer.generated.h"

class UISLControlMenuWidget;
class UWidgetComponent;
class UWidgetInteractionComponent;

/**
 * Native base of BP_MenuContainer, a control menu placed in the world.
 * The Blueprint adds the components: a WidgetComponent showing WBP_ControlMenu and a
 * WidgetInteractionComponent that lets the mouse press its buttons.
 */
UCLASS()
class ISL_UE5_7_API AISLMenuContainer : public AActor
{
	GENERATED_BODY()

public:
	/** The menu widget, created on demand. Null if the WidgetComponent does not show a UISLControlMenuWidget. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Menu")
	UISLControlMenuWidget* GetControlMenu();

	UFUNCTION(BlueprintPure, Category = "ISL|Menu")
	UWidgetComponent* GetMenuWidgetComponent() const;

	UFUNCTION(BlueprintPure, Category = "ISL|Menu")
	UWidgetInteractionComponent* GetWidgetInteraction() const;

	/** Forward left mouse button presses to the WidgetInteraction component. */
	UPROPERTY(EditAnywhere, Category = "ISL|Menu")
	bool bForwardMouseClicks = true;

protected:
	virtual void BeginPlay() override;

private:
	void HandleMousePressed();
	void HandleMouseReleased();
};
